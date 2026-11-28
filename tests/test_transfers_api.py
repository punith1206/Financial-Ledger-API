import uuid

from fastapi.testclient import TestClient


def _create_wallet(
    client: TestClient,
    *,
    name: str,
    email: str,
    currency: str = "INR",
    balance: int = 0,
) -> str:
    user_response = client.post("/v1/users", json={"name": name, "email": email})
    assert user_response.status_code == 201
    wallet_response = client.post(
        "/v1/wallets",
        json={
            "user_id": user_response.json()["id"],
            "currency": currency,
            "opening_balance_minor": balance,
        },
    )
    assert wallet_response.status_code == 201
    return wallet_response.json()["id"]


def _transfer_body(source_id: str, destination_id: str, amount: object = 100) -> dict:
    return {
        "source_wallet_id": source_id,
        "destination_wallet_id": destination_id,
        "amount_minor": amount,
        "currency": "INR",
    }


def test_create_transfer_and_replay_returns_same_response(client: TestClient) -> None:
    source_id = _create_wallet(
        client,
        name="Alice",
        email="alice-api-transfer@example.com",
        balance=500,
    )
    destination_id = _create_wallet(
        client,
        name="Bob",
        email="bob-api-transfer@example.com",
    )
    body = _transfer_body(source_id, destination_id)

    first = client.post("/v1/transfers", json=body, headers={"Idempotency-Key": "api-transfer-1"})
    replay = client.post("/v1/transfers", json=body, headers={"Idempotency-Key": "api-transfer-1"})

    assert first.status_code == 201
    assert first.json()["type"] == "transfer"
    assert first.json()["amount_minor"] == 100
    assert len(first.json()["entries"]) == 2
    assert replay.status_code == 201
    assert replay.json() == first.json()
    assert replay.headers.get("idempotent-replayed") == "true"
    assert first.headers.get("idempotent-replayed") is None

    source = client.get(f"/v1/wallets/{source_id}").json()
    destination = client.get(f"/v1/wallets/{destination_id}").json()
    assert source["balance_minor"] == 400
    assert destination["balance_minor"] == 100


def test_transfer_requires_valid_idempotency_key(client: TestClient) -> None:
    source_id = _create_wallet(
        client,
        name="Alice",
        email="alice-api-key@example.com",
        balance=100,
    )
    destination_id = _create_wallet(
        client,
        name="Bob",
        email="bob-api-key@example.com",
    )
    body = _transfer_body(source_id, destination_id)

    missing = client.post("/v1/transfers", json=body)
    malformed = client.post(
        "/v1/transfers",
        json=body,
        headers={"Idempotency-Key": "bad key"},
    )

    assert missing.status_code == 400
    assert missing.json()["code"] == "BAD_REQUEST"
    assert malformed.status_code == 400
    assert malformed.json()["code"] == "BAD_REQUEST"


def test_reusing_transfer_key_with_different_body_returns_422(client: TestClient) -> None:
    source_id = _create_wallet(
        client,
        name="Alice",
        email="alice-api-mismatch@example.com",
        balance=500,
    )
    destination_id = _create_wallet(
        client,
        name="Bob",
        email="bob-api-mismatch@example.com",
    )
    headers = {"Idempotency-Key": "api-transfer-mismatch"}
    first = client.post(
        "/v1/transfers",
        json=_transfer_body(source_id, destination_id, 100),
        headers=headers,
    )
    mismatch = client.post(
        "/v1/transfers",
        json=_transfer_body(source_id, destination_id, 200),
        headers=headers,
    )

    assert first.status_code == 201
    assert mismatch.status_code == 422
    assert mismatch.json()["code"] == "IDEMPOTENCY_KEY_REUSED"
    assert client.get(f"/v1/wallets/{source_id}").json()["balance_minor"] == 400


def test_transfer_rejects_unknown_wallet(client: TestClient) -> None:
    source_id = _create_wallet(
        client,
        name="Alice",
        email="alice-api-unknown@example.com",
        balance=100,
    )

    response = client.post(
        "/v1/transfers",
        json=_transfer_body(source_id, str(uuid.uuid4())),
        headers={"Idempotency-Key": "api-transfer-unknown"},
    )

    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"


def test_transfer_rejects_same_wallet_and_currency_mismatch(client: TestClient) -> None:
    inr_id = _create_wallet(
        client,
        name="Alice",
        email="alice-api-rules@example.com",
        balance=100,
    )
    usd_id = _create_wallet(
        client,
        name="Bob",
        email="bob-api-rules@example.com",
        currency="USD",
    )

    same_wallet = client.post(
        "/v1/transfers",
        json=_transfer_body(inr_id, inr_id),
        headers={"Idempotency-Key": "api-transfer-same"},
    )
    currency_mismatch = client.post(
        "/v1/transfers",
        json=_transfer_body(inr_id, usd_id),
        headers={"Idempotency-Key": "api-transfer-currency"},
    )

    assert same_wallet.status_code == 422
    assert same_wallet.json()["code"] == "SAME_WALLET"
    assert currency_mismatch.status_code == 422
    assert currency_mismatch.json()["code"] == "CURRENCY_MISMATCH"


def test_transfer_rejects_insufficient_funds_without_debiting(client: TestClient) -> None:
    source_id = _create_wallet(
        client,
        name="Alice",
        email="alice-api-insufficient@example.com",
        balance=50,
    )
    destination_id = _create_wallet(
        client,
        name="Bob",
        email="bob-api-insufficient@example.com",
    )

    response = client.post(
        "/v1/transfers",
        json=_transfer_body(source_id, destination_id, 51),
        headers={"Idempotency-Key": "api-transfer-insufficient"},
    )

    assert response.status_code == 422
    assert response.json()["code"] == "INSUFFICIENT_FUNDS"
    assert client.get(f"/v1/wallets/{source_id}").json()["balance_minor"] == 50
    assert client.get(f"/v1/wallets/{destination_id}").json()["balance_minor"] == 0


def test_transfer_rejects_malformed_wallet_ids_and_amounts(client: TestClient) -> None:
    source_id = _create_wallet(
        client,
        name="Alice",
        email="alice-api-validation@example.com",
        balance=500,
    )
    destination_id = _create_wallet(
        client,
        name="Bob",
        email="bob-api-validation@example.com",
    )
    malformed_id = client.post(
        "/v1/transfers",
        json=_transfer_body("not-a-uuid", destination_id),
        headers={"Idempotency-Key": "api-transfer-malformed-id"},
    )
    assert malformed_id.status_code == 400
    assert malformed_id.json()["code"] == "BAD_REQUEST"

    for idx, amount in enumerate((-1, 0, 1.5, "100"), start=1):
        response = client.post(
            "/v1/transfers",
            json=_transfer_body(source_id, destination_id, amount),
            headers={"Idempotency-Key": f"api-transfer-invalid-{idx}"},
        )
        assert response.status_code == 400
        assert response.json()["code"] == "BAD_REQUEST"

def test_get_transfer_returns_transaction_and_ledger_entries(client: TestClient) -> None:
    source_id = _create_wallet(
        client,
        name="Alice",
        email="alice-api-get-transfer@example.com",
        balance=500,
    )
    destination_id = _create_wallet(
        client,
        name="Bob",
        email="bob-api-get-transfer@example.com",
    )
    created = client.post(
        "/v1/transfers",
        json=_transfer_body(source_id, destination_id, 125),
        headers={"Idempotency-Key": "api-get-transfer"},
    )
    assert created.status_code == 201

    fetched = client.get(f"/v1/transfers/{created.json()['id']}")

    assert fetched.status_code == 200
    assert fetched.json() == created.json()
    assert fetched.json()["source_wallet_id"] == source_id
    assert fetched.json()["destination_wallet_id"] == destination_id
    assert len(fetched.json()["entries"]) == 2


def test_get_transfer_returns_404_for_unknown_or_non_transfer_id(client: TestClient) -> None:
    user_id = client.post(
        "/v1/users",
        json={"name": "Alice", "email": "alice-api-opening-tx@example.com"},
    ).json()["id"]
    wallet_id = client.post(
        "/v1/wallets",
        json={"user_id": user_id, "currency": "INR", "opening_balance_minor": 75},
    ).json()["id"]
    opening_entries = client.get(f"/v1/wallets/{wallet_id}/entries").json()["entries"]
    opening_transaction_id = opening_entries[0]["transaction_id"]

    unknown = client.get(f"/v1/transfers/{uuid.uuid4()}")
    opening = client.get(f"/v1/transfers/{opening_transaction_id}")

    assert unknown.status_code == 404
    assert unknown.json()["code"] == "NOT_FOUND"
    assert opening.status_code == 404
    assert opening.json()["code"] == "NOT_FOUND"


def test_get_transfer_rejects_malformed_id(client: TestClient) -> None:
    response = client.get("/v1/transfers/not-a-uuid")

    assert response.status_code == 400
    assert response.json()["code"] == "BAD_REQUEST"