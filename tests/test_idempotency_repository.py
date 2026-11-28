import json
import sqlite3
from contextlib import closing

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.domain.ledger import compute_request_hash
from app.persistence.database import read_transaction, write_transaction
from app.persistence.repositories.idempotency_repository import (
    get_idempotency_record,
    insert_idempotency_record,
)

NOW = "2026-11-27T15:00:00+00:00"


def test_insert_then_get_returns_stored_record(app: FastAPI, client: TestClient) -> None:
    body = {"source_wallet_id": "w1", "destination_wallet_id": "w2", "amount_minor": 100}
    request_hash = compute_request_hash("POST", "/v1/transfers", body)
    response_body = json.dumps({"id": "tx1", "amount_minor": 100})

    with closing(app.state.db_provider.get_connection()) as conn:
        with write_transaction(conn):
            inserted = insert_idempotency_record(
                conn, "key-1", request_hash, 201, response_body, NOW
            )
        with read_transaction(conn):
            fetched = get_idempotency_record(conn, "key-1")

    assert fetched == inserted
    assert fetched is not None
    assert fetched.request_hash == request_hash
    assert fetched.response_status == 201
    assert json.loads(fetched.response_body) == {"id": "tx1", "amount_minor": 100}


def test_get_unknown_key_returns_none(app: FastAPI, client: TestClient) -> None:
    with closing(app.state.db_provider.get_connection()) as conn, read_transaction(conn):
        assert get_idempotency_record(conn, "missing-key") is None


def test_duplicate_key_raises_integrity_error_and_keeps_original(
    app: FastAPI, client: TestClient
) -> None:
    with closing(app.state.db_provider.get_connection()) as conn:
        with write_transaction(conn):
            insert_idempotency_record(conn, "key-1", "hash-a", 201, "{}", NOW)

        with pytest.raises(sqlite3.IntegrityError), write_transaction(conn):
            insert_idempotency_record(conn, "key-1", "hash-b", 422, "{}", NOW)

        with read_transaction(conn):
            fetched = get_idempotency_record(conn, "key-1")

    assert fetched is not None
    assert fetched.request_hash == "hash-a"
    assert fetched.response_status == 201


def test_record_rolls_back_with_its_transaction(app: FastAPI, client: TestClient) -> None:
    with closing(app.state.db_provider.get_connection()) as conn:
        with pytest.raises(RuntimeError), write_transaction(conn):
            insert_idempotency_record(conn, "key-2", "hash-a", 201, "{}", NOW)
            raise RuntimeError("simulated failure")

        with read_transaction(conn):
            assert get_idempotency_record(conn, "key-2") is None