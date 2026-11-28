import json
from contextlib import closing
from typing import Any

from app.config import Settings
from app.domain.accounting import build_transfer_entries
from app.domain.ledger import chain_entries, compute_request_hash
from app.domain.rules import (
    validate_amount_minor,
    validate_currency,
    validate_transfer,
    validate_uuid,
)
from app.errors import AppError
from app.persistence.database import read_transaction, write_transaction
from app.persistence.repositories.idempotency_repository import (
    get_idempotency_record,
    insert_idempotency_record,
)
from app.persistence.repositories.ledger_entry_repository import (
    get_last_entry_hash,
    insert_ledger_entries,
    list_entries_by_transaction,
)
from app.persistence.repositories.transaction_repository import (
    create_transaction,
    get_transaction_by_id,
)
from app.persistence.repositories.wallet_repository import (
    get_wallet_by_id,
    update_wallet_balance,
)
from app.providers import ClockProvider, DatabaseConnectionProvider, IdentifierProvider


class TransferService:
    def __init__(
        self,
        db_provider: DatabaseConnectionProvider,
        clock_provider: ClockProvider,
        id_provider: IdentifierProvider,
        settings: Settings,
    ) -> None:
        self.db_provider = db_provider
        self.clock_provider = clock_provider
        self.id_provider = id_provider
        self.settings = settings

    def get_transfer(self, transfer_id: str) -> dict[str, Any]:
            valid_transfer_id = validate_uuid(transfer_id, "transfer_id")

            with closing(self.db_provider.get_connection()) as conn, read_transaction(conn):
                transaction = get_transaction_by_id(conn, valid_transfer_id)
                if transaction is None or transaction.type != "transfer":
                    raise AppError(404, "NOT_FOUND", "Transfer not found.")

                entries = list_entries_by_transaction(conn, transaction.id)
                debit_entry = next((entry for entry in entries if entry.direction == "DEBIT"), None)
                credit_entry = next((entry for entry in entries if entry.direction == "CREDIT"), None)
                if debit_entry is None or credit_entry is None:
                    raise AppError(500, "INTERNAL_ERROR", "Transfer ledger entries are incomplete.")

                return {
                    "id": transaction.id,
                    "type": transaction.type,
                    "source_wallet_id": debit_entry.wallet_id,
                    "destination_wallet_id": credit_entry.wallet_id,
                    "amount_minor": transaction.amount_minor,
                    "currency": transaction.currency,
                    "created_at": transaction.created_at,
                    "entries": [
                        {
                            "seq": entry.seq,
                            "transaction_id": entry.transaction_id,
                            "wallet_id": entry.wallet_id,
                            "direction": entry.direction,
                            "amount_minor": entry.amount_minor,
                            "currency": entry.currency,
                            "created_at": entry.created_at,
                            "prev_hash": entry.prev_hash,
                            "entry_hash": entry.entry_hash,
                        }
                        for entry in entries
                    ],
                }

    def create_transfer(
        self,
        idempotency_key: str,
        source_wallet_id: str,
        destination_wallet_id: str,
        amount_minor: int,
        currency: str,
    ) -> tuple[int, dict[str, Any], bool]:
        # Keep this canonical request shape aligned with the HTTP body used by the API.
        body = {
            "source_wallet_id": source_wallet_id,
            "destination_wallet_id": destination_wallet_id,
            "amount_minor": amount_minor,
            "currency": currency,
        }
        request_hash = compute_request_hash("POST", "/v1/transfers", body)

        with closing(self.db_provider.get_connection()) as conn, write_transaction(conn):
            existing = get_idempotency_record(conn, idempotency_key)
            if existing is not None:
                if existing.request_hash != request_hash:
                    raise AppError(
                        422,
                        "IDEMPOTENCY_KEY_REUSED",
                        "Idempotency-Key was already used for a different request.",
                    )
                return existing.response_status, json.loads(existing.response_body), True

            valid_source_id = validate_uuid(source_wallet_id, "source_wallet_id")
            valid_destination_id = validate_uuid(destination_wallet_id, "destination_wallet_id")
            source = get_wallet_by_id(conn, valid_source_id)
            destination = get_wallet_by_id(conn, valid_destination_id)
            if source is None or destination is None:
                raise AppError(404, "NOT_FOUND", "Wallet not found.")

            valid_currency = validate_currency(currency, self.settings.supported_currencies)
            valid_amount = validate_amount_minor(
                amount_minor,
                max_amount_minor=self.settings.max_amount_minor,
            )
            validate_transfer(
                source.to_state(), destination.to_state(), valid_amount, valid_currency
            )

            now_iso = self.clock_provider.now_utc().isoformat()
            transaction_id = self.id_provider.new_id()
            create_transaction(
                conn,
                transaction_id=transaction_id,
                tx_type="transfer",
                amount_minor=valid_amount,
                currency=valid_currency,
                created_at=now_iso,
            )
            drafts = build_transfer_entries(
                source_wallet_id=source.id,
                destination_wallet_id=destination.id,
                amount_minor=valid_amount,
                currency=valid_currency,
            )
            chained = chain_entries(
                drafts,
                transaction_id=transaction_id,
                created_at=now_iso,
                initial_prev_hash=get_last_entry_hash(conn),
            )
            entries = insert_ledger_entries(conn, chained)

            update_wallet_balance(conn, source.id, source.balance_minor - valid_amount)
            update_wallet_balance(conn, destination.id, destination.balance_minor + valid_amount)

            response_body: dict[str, Any] = {
                "id": transaction_id,
                "type": "transfer",
                "source_wallet_id": source.id,
                "destination_wallet_id": destination.id,
                "amount_minor": valid_amount,
                "currency": valid_currency,
                "created_at": now_iso,
                "entries": [
                    {
                        "seq": entry.seq,
                        "transaction_id": entry.transaction_id,
                        "wallet_id": entry.wallet_id,
                        "direction": entry.direction,
                        "amount_minor": entry.amount_minor,
                        "currency": entry.currency,
                        "created_at": entry.created_at,
                        "prev_hash": entry.prev_hash,
                        "entry_hash": entry.entry_hash,
                    }
                    for entry in entries
                ],
            }
            insert_idempotency_record(
                conn,
                key=idempotency_key,
                request_hash=request_hash,
                response_status=201,
                response_body=json.dumps(response_body, separators=(",", ":")),
                created_at=now_iso,
            )
            return 201, response_body, False