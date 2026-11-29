from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.errors import AppError
from app.persistence.database import read_transaction
from app.services.reversal_service import ReversalService


def _create_wallet(
    client: TestClient,
    *,
    name: str,
    email: str,
    opening_balance_minor: int,
) -> str:
    user_response = client.post("/v1/users", json={"name": name, "email": email})
    assert user_response.status_code == 201
    wallet_response = client.post(
        "/v1/wallets",
        json={
            "user_id": user_response.json()["id"],
            "currency": "INR",
            "opening_balance_minor": opening_balance_minor,
        },
    )
    assert wallet_response.status_code == 201
    return wallet_response.json()["id"]


def _assert_ledger_balanced(app: FastAPI) -> None:
    with closing(app.state.db_provider.get_connection()) as conn, read_transaction(conn):
        totals = conn.execute(
            "SELECT "
            "COALESCE(SUM(CASE WHEN direction = 'DEBIT' THEN amount_minor ELSE 0 END), 0) "
            "AS debits, "
            "COALESCE(SUM(CASE WHEN direction = 'CREDIT' THEN amount_minor ELSE 0 END), 0) "
            "AS credits FROM ledger_entries"
        ).fetchone()
    assert totals["debits"] == totals["credits"]


def test_concurrent_reversals_create_only_one_reversal(
    app: FastAPI,
    client: TestClient,
) -> None:
    source_id = _create_wallet(
        client,
        name="Alice",
        email="alice-reversal-race@example.com",
        opening_balance_minor=600,
    )
    destination_id = _create_wallet(
        client,
        name="Bob",
        email="bob-reversal-race@example.com",
        opening_balance_minor=0,
    )
    original = client.post(
        "/v1/transfers",
        json={
            "source_wallet_id": source_id,
            "destination_wallet_id": destination_id,
            "amount_minor": 250,
            "currency": "INR",
        },
        headers={"Idempotency-Key": "reversal-race-transfer"},
    )
    assert original.status_code == 201

    service = ReversalService(
        db_provider=app.state.db_provider,
        clock_provider=app.state.clock_provider,
        id_provider=app.state.id_provider,
    )
    barrier = Barrier(2)

    def reverse(key: str) -> tuple[int, str | None]:
        barrier.wait()
        try:
            status, _body, _replayed = service.create_reversal(original.json()["id"], key)
            return status, None
        except AppError as exc:
            return exc.status_code, exc.code

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(reverse, ("reversal-race-a", "reversal-race-b")))

    assert Counter(status for status, _code in results) == {201: 1, 409: 1}
    assert (201, None) in results
    assert (409, "CONFLICT") in results
    assert client.get(f"/v1/wallets/{source_id}").json()["balance_minor"] == 600
    assert client.get(f"/v1/wallets/{destination_id}").json()["balance_minor"] == 0

    with closing(app.state.db_provider.get_connection()) as conn, read_transaction(conn):
        reversal_count = conn.execute(
            "SELECT COUNT(*) FROM ledger_transactions "
            "WHERE type = 'reversal' AND reverses_transaction_id = ?",
            (original.json()["id"],),
        ).fetchone()[0]
    assert reversal_count == 1
    _assert_ledger_balanced(app)


def test_api_has_no_ledger_edit_or_delete_routes(app: FastAPI) -> None:
    mutation_methods = {"PUT", "PATCH", "DELETE"}
    paths = app.openapi()["paths"]
    ledger_paths = {
        path: operations
        for path, operations in paths.items()
        if any(marker in path for marker in ("/ledger", "/entries", "/transactions"))
    }

    assert any(
        "get" in operations and path.endswith("/entries")
        for path, operations in ledger_paths.items()
    )
    assert all(
        not mutation_methods.intersection(method.upper() for method in operations)
        for operations in ledger_paths.values()
    )