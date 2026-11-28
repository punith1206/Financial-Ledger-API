import json
from contextlib import closing

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.errors import AppError
from app.persistence.database import read_transaction
from app.persistence.repositories.idempotency_repository import get_idempotency_record
from app.persistence.repositories.ledger_entry_repository import list_entries_by_transaction
from app.persistence.repositories.transaction_repository import get_transaction_by_id
from app.persistence.repositories.wallet_repository import get_wallet_by_id
from app.services.transfer_service import TransferService


def _create_wallet(client: TestClient, name: str, email: str, balance: int) -> str:
    user_response = client.post("/v1/users", json={"name": name, "email": email})
    assert user_response.status_code == 201
    wallet_response = client.post(
        "/v1/wallets",
        json={
            "user_id": user_response.json()["id"],
            "currency": "INR",
            "opening_balance_minor": balance,
        },
    )
    assert wallet_response.status_code == 201
    return wallet_response.json()["id"]


def _service(app: FastAPI) -> TransferService:
    return TransferService(
        db_provider=app.state.db_provider,
        clock_provider=app.state.clock_provider,
        id_provider=app.state.id_provider,
        settings=app.state.settings,
    )


def _state(app: FastAPI) -> tuple[list[tuple], list[tuple], list[tuple], list[tuple]]:
    with closing(app.state.db_provider.get_connection()) as conn, read_transaction(conn):
        wallets = [tuple(row) for row in conn.execute(
            "SELECT id, balance_minor FROM wallets ORDER BY id"
        ).fetchall()]
        transactions = [tuple(row) for row in conn.execute(
            "SELECT id, type, amount_minor FROM ledger_transactions ORDER BY id"
        ).fetchall()]
        entries = [tuple(row) for row in conn.execute(
            "SELECT seq, transaction_id, wallet_id, direction, amount_minor, entry_hash "
            "FROM ledger_entries ORDER BY seq"
        ).fetchall()]
        idempotency = [tuple(row) for row in conn.execute(
            "SELECT key, request_hash, response_status, response_body "
            "FROM idempotency_keys ORDER BY key"
        ).fetchall()]
    return wallets, transactions, entries, idempotency


def test_create_transfer_writes_transaction_entries_balances_and_response(
    app: FastAPI, client: TestClient
) -> None:
    source_id = _create_wallet(client, "Alice", "alice-transfer@example.com", 1000)
    destination_id = _create_wallet(client, "Bob", "bob-transfer@example.com", 0)

    status, body, replayed = _service(app).create_transfer(
        "transfer-1", source_id, destination_id, 300, "INR"
    )

    assert status == 201
    assert replayed is False
    assert body["type"] == "transfer"
    assert body["source_wallet_id"] == source_id
    assert body["destination_wallet_id"] == destination_id
    assert body["amount_minor"] == 300
    assert len(body["entries"]) == 2
    assert [entry["direction"] for entry in body["entries"]] == ["DEBIT", "CREDIT"]

    with closing(app.state.db_provider.get_connection()) as conn, read_transaction(conn):
        source = get_wallet_by_id(conn, source_id)
        destination = get_wallet_by_id(conn, destination_id)
        transaction = get_transaction_by_id(conn, body["id"])
        stored_entries = list_entries_by_transaction(conn, body["id"])
        idempotency = get_idempotency_record(conn, "transfer-1")

    assert source is not None and source.balance_minor == 700
    assert destination is not None and destination.balance_minor == 300
    assert transaction is not None and transaction.type == "transfer"
    assert len(stored_entries) == 2
    assert idempotency is not None and idempotency.response_status == 201
    assert json.loads(idempotency.response_body) == body


def test_replay_returns_original_response_without_writes(app: FastAPI, client: TestClient) -> None:
    source_id = _create_wallet(client, "Alice", "alice-replay@example.com", 100)
    destination_id = _create_wallet(client, "Bob", "bob-replay@example.com", 0)
    service = _service(app)

    first = service.create_transfer("transfer-replay", source_id, destination_id, 100, "INR")
    before_replay = _state(app)
    replay = service.create_transfer("transfer-replay", source_id, destination_id, 100, "INR")

    assert first[0:2] == replay[0:2]
    assert first[2] is False
    assert replay[2] is True
    assert _state(app) == before_replay


def test_reusing_key_for_different_request_returns_422_without_writes(
    app: FastAPI, client: TestClient
) -> None:
    source_id = _create_wallet(client, "Alice", "alice-mismatch@example.com", 500)
    destination_id = _create_wallet(client, "Bob", "bob-mismatch@example.com", 0)
    service = _service(app)
    service.create_transfer("transfer-mismatch", source_id, destination_id, 100, "INR")
    before_mismatch = _state(app)

    with pytest.raises(AppError) as exc_info:
        service.create_transfer("transfer-mismatch", source_id, destination_id, 200, "INR")

    assert exc_info.value.status_code == 422
    assert _state(app) == before_mismatch


def test_insufficient_funds_writes_nothing_and_does_not_store_key(
    app: FastAPI, client: TestClient
) -> None:
    source_id = _create_wallet(client, "Alice", "alice-funds@example.com", 50)
    destination_id = _create_wallet(client, "Bob", "bob-funds@example.com", 0)
    before_transfer = _state(app)

    with pytest.raises(AppError) as exc_info:
        _service(app).create_transfer("transfer-too-large", source_id, destination_id, 51, "INR")

    assert exc_info.value.status_code == 422
    assert exc_info.value.code == "INSUFFICIENT_FUNDS"
    assert _state(app) == before_transfer


def test_transfer_rolls_back_every_write_when_balance_update_fails(
    app: FastAPI, client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    source_id = _create_wallet(client, "Alice", "alice-rollback@example.com", 500)
    destination_id = _create_wallet(client, "Bob", "bob-rollback@example.com", 0)
    before_transfer = _state(app)

    def fail_balance_update(*_args, **_kwargs) -> None:
        raise RuntimeError("simulated balance update failure")

    monkeypatch.setattr("app.services.transfer_service.update_wallet_balance", fail_balance_update)

    with pytest.raises(RuntimeError, match="simulated balance update failure"):
        _service(app).create_transfer("transfer-rollback", source_id, destination_id, 100, "INR")

    assert _state(app) == before_transfer