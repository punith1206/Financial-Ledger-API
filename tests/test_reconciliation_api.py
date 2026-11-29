from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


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


def test_reconciliation_rejects_missing_and_wrong_token_before_database_access(
    app: FastAPI,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_if_database_is_opened():
        raise AssertionError("Unauthorized reconciliation must not access the database.")

    monkeypatch.setattr(app.state.db_provider, "get_connection", fail_if_database_is_opened)

    missing = client.get("/v1/admin/reconciliation")
    wrong = client.get(
        "/v1/admin/reconciliation",
        headers={"X-Admin-Token": "wrong-token"},
    )

    assert missing.status_code == 401
    assert missing.json()["code"] == "UNAUTHORIZED"
    assert wrong.status_code == 401
    assert wrong.json()["code"] == "UNAUTHORIZED"


def test_reconciliation_rejects_token_when_admin_token_is_unconfigured(tmp_path: Path) -> None:
    app = create_app(Settings(database_path=str(tmp_path / "unconfigured_admin.db")))

    with TestClient(app) as client:
        response = client.get(
            "/v1/admin/reconciliation",
            headers={"X-Admin-Token": "some-token"},
        )

    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


def test_reconciliation_passes_after_transfer_and_reversal(
    client: TestClient,
) -> None:
    source_id = _create_wallet(
        client,
        name="Alice",
        email="alice-reconciliation-api@example.com",
        opening_balance_minor=300,
    )
    destination_id = _create_wallet(
        client,
        name="Bob",
        email="bob-reconciliation-api@example.com",
        opening_balance_minor=0,
    )
    transfer = client.post(
        "/v1/transfers",
        json={
            "source_wallet_id": source_id,
            "destination_wallet_id": destination_id,
            "amount_minor": 100,
            "currency": "INR",
        },
        headers={"Idempotency-Key": "reconciliation-api-transfer"},
    )
    assert transfer.status_code == 201
    reversal = client.post(
        f"/v1/transfers/{transfer.json()['id']}/reversal",
        headers={"Idempotency-Key": "reconciliation-api-reversal"},
    )
    assert reversal.status_code == 201

    report = client.get(
        "/v1/admin/reconciliation",
        headers={"X-Admin-Token": "test-admin-token"},
    )

    assert report.status_code == 200
    assert report.json() == {
        "status": "PASS",
        "wallets_checked": 4,
        "entries_checked": 6,
        "problems": [],
    }