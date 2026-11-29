from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from pathlib import Path
from threading import Barrier

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.persistence.database import write_transaction


def _create_user_and_wallet(
    client: TestClient,
    *,
    name: str,
    email: str,
    opening_balance_minor: int,
) -> tuple[str, str]:
    user = client.post("/v1/users", json={"name": name, "email": email})
    assert user.status_code == 201
    wallet = client.post(
        "/v1/wallets",
        json={
            "user_id": user.json()["id"],
            "currency": "INR",
            "opening_balance_minor": opening_balance_minor,
        },
    )
    assert wallet.status_code == 201
    return user.json()["id"], wallet.json()["id"]


def _transfer_body(source_id: str, destination_id: str, amount_minor: int) -> dict:
    return {
        "source_wallet_id": source_id,
        "destination_wallet_id": destination_id,
        "amount_minor": amount_minor,
        "currency": "INR",
    }


def test_full_user_wallet_transfer_concurrency_reversal_and_reconciliation(
    client: TestClient,
) -> None:
    _alice_id, alice_wallet_id = _create_user_and_wallet(
        client,
        name="Alice",
        email="alice-e2e@example.com",
        opening_balance_minor=100,
    )
    _bob_id, bob_wallet_id = _create_user_and_wallet(
        client,
        name="Bob",
        email="bob-e2e@example.com",
        opening_balance_minor=0,
    )

    initial_body = _transfer_body(alice_wallet_id, bob_wallet_id, 10)
    initial_headers = {"Idempotency-Key": "e2e-initial-transfer"}
    initial = client.post("/v1/transfers", json=initial_body, headers=initial_headers)
    replay = client.post("/v1/transfers", json=initial_body, headers=initial_headers)
    assert initial.status_code == 201
    assert replay.status_code == 201
    assert replay.json() == initial.json()
    assert replay.headers.get("idempotent-replayed") == "true"

    barrier = Barrier(2)

    def concurrent_spend(key: str):
        barrier.wait()
        return client.post(
            "/v1/transfers",
            json=_transfer_body(alice_wallet_id, bob_wallet_id, 80),
            headers={"Idempotency-Key": key},
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        concurrent_responses = list(
            executor.map(concurrent_spend, ("e2e-spend-a", "e2e-spend-b"))
        )

    concurrent_statuses = sorted(response.status_code for response in concurrent_responses)
    assert concurrent_statuses == [201, 422]
    insufficient = next(response for response in concurrent_responses if response.status_code == 422)
    assert insufficient.json()["code"] == "INSUFFICIENT_FUNDS"

    reversal = client.post(
        f"/v1/transfers/{initial.json()['id']}/reversal",
        headers={"Idempotency-Key": "e2e-initial-reversal"},
    )
    assert reversal.status_code == 201
    assert reversal.json()["type"] == "reversal"
    assert client.get(f"/v1/wallets/{alice_wallet_id}").json()["balance_minor"] == 20
    assert client.get(f"/v1/wallets/{bob_wallet_id}").json()["balance_minor"] == 80

    report = client.get(
        "/v1/admin/reconciliation",
        headers={"X-Admin-Token": "test-admin-token"},
    )
    assert report.status_code == 200
    assert report.json() == {
        "status": "PASS",
        "wallets_checked": 4,
        "entries_checked": 8,
        "problems": [],
    }


@contextmanager
def _tamper_ready_client(
    tmp_path: Path,
) -> Iterator[tuple[FastAPI, TestClient, str, str, str]]:
    app = create_app(
        Settings(
            database_path=str(tmp_path / "tamper_ledger.db"),
            admin_token="test-admin-token",
        )
    )
    with TestClient(app) as client:
        _user_id, wallet_id = _create_user_and_wallet(
            client,
            name="Tamper Source",
            email=f"tamper-source-{tmp_path.name}@example.com",
            opening_balance_minor=100,
        )
        _destination_user_id, destination_wallet_id = _create_user_and_wallet(
            client,
            name="Tamper Destination",
            email=f"tamper-destination-{tmp_path.name}@example.com",
            opening_balance_minor=0,
        )
        transfer = client.post(
            "/v1/transfers",
            json=_transfer_body(wallet_id, destination_wallet_id, 10),
            headers={"Idempotency-Key": "tamper-test-transfer"},
        )
        assert transfer.status_code == 201
        yield app, client, wallet_id, destination_wallet_id, transfer.json()["id"]


def test_reconciliation_detects_tampered_ledger_entry_and_reports_first_sequence(
    tmp_path: Path,
) -> None:
    with _tamper_ready_client(tmp_path) as (
        app,
        client,
        _source_id,
        _destination_id,
        _transaction_id,
    ):
        with closing(app.state.db_provider.get_connection()) as conn, write_transaction(conn):
            conn.execute("DROP TRIGGER trg_ledger_entries_no_update")
            conn.execute("UPDATE ledger_entries SET amount_minor = 11 WHERE seq = 4")

        report = client.get(
            "/v1/admin/reconciliation",
            headers={"X-Admin-Token": "test-admin-token"},
        )

        assert report.status_code == 200
        body = report.json()
        assert body["status"] == "FAIL"
        hash_problems = [
            problem
            for problem in body["problems"]
            if problem["code"] in {"ENTRY_HASH_MISMATCH", "HASH_LINK_MISMATCH"}
        ]
        assert hash_problems
        assert hash_problems[0]["entry_seq"] == 4


def test_reconciliation_detects_tampered_wallet_balance(tmp_path: Path) -> None:
    with _tamper_ready_client(tmp_path) as (
        app,
        client,
        source_id,
        _destination_id,
        _transaction_id,
    ):
        with closing(app.state.db_provider.get_connection()) as conn, write_transaction(conn):
            conn.execute(
                "UPDATE wallets SET balance_minor = balance_minor + 1 WHERE id = ?",
                (source_id,),
            )

        report = client.get(
            "/v1/admin/reconciliation",
            headers={"X-Admin-Token": "test-admin-token"},
        )

        assert report.status_code == 200
        body = report.json()
        assert body["status"] == "FAIL"
        wallet_problems = [
            problem
            for problem in body["problems"]
            if problem["code"] == "WALLET_BALANCE_MISMATCH"
        ]
        assert any(problem["wallet_id"] == source_id for problem in wallet_problems)