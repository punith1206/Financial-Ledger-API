import json
from contextlib import closing
from typing import Any

from app.domain.accounting import EntryDraft, build_reversal_entries
from app.domain.ledger import chain_entries, compute_request_hash
from app.domain.rules import ensure_sufficient_balance, validate_reversal_target, validate_uuid
from app.errors import AppError
from app.persistence.database import write_transaction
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
    has_reversal,
)
from app.persistence.repositories.wallet_repository import get_wallet_by_id, update_wallet_balance
from app.providers import ClockProvider, DatabaseConnectionProvider, IdentifierProvider


class ReversalService:
    def __init__(
        self,
        db_provider: DatabaseConnectionProvider,
        clock_provider: ClockProvider,
        id_provider: IdentifierProvider,
    ) -> None:
        self.db_provider = db_provider
        self.clock_provider = clock_provider
        self.id_provider = id_provider

    def create_reversal(
        self,
        transfer_id: str,
        idempotency_key: str,
    ) -> tuple[int, dict[str, Any], bool]:
        request_path = f"/v1/transfers/{transfer_id}/reversal"
        request_hash = compute_request_hash("POST", request_path)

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

            valid_transfer_id = validate_uuid(transfer_id, "transfer_id")
            original = get_transaction_by_id(conn, valid_transfer_id)
            if original is None:
                raise AppError(404, "NOT_FOUND", "Transfer not found.")
            validate_reversal_target(original.type, has_reversal(conn, original.id))

            original_entries = list_entries_by_transaction(conn, original.id)
            original_drafts = [
                EntryDraft(
                    wallet_id=entry.wallet_id,
                    direction=entry.direction,
                    amount_minor=entry.amount_minor,
                    currency=entry.currency,
                )
                for entry in original_entries
            ]
            reversal_drafts = build_reversal_entries(original_drafts)

            wallets = {}
            for draft in reversal_drafts:
                wallet = get_wallet_by_id(conn, draft.wallet_id)
                if wallet is None:
                    raise AppError(404, "NOT_FOUND", "Wallet not found.")
                if wallet.currency != original.currency:
                    raise AppError(
                        500,
                        "INTERNAL_ERROR",
                        "Transfer ledger currency is inconsistent.",
                    )
                wallets[draft.wallet_id] = wallet
                if draft.direction == "DEBIT":
                    ensure_sufficient_balance(wallet.to_state(), draft.amount_minor)

            now_iso = self.clock_provider.now_utc().isoformat()
            reversal_id = self.id_provider.new_id()
            create_transaction(
                conn,
                transaction_id=reversal_id,
                tx_type="reversal",
                amount_minor=original.amount_minor,
                currency=original.currency,
                created_at=now_iso,
                reverses_transaction_id=original.id,
            )
            chained = chain_entries(
                reversal_drafts,
                transaction_id=reversal_id,
                created_at=now_iso,
                initial_prev_hash=get_last_entry_hash(conn),
            )
            entries = insert_ledger_entries(conn, chained)

            for draft in reversal_drafts:
                wallet = wallets[draft.wallet_id]
                delta = draft.amount_minor if draft.direction == "CREDIT" else -draft.amount_minor
                update_wallet_balance(conn, wallet.id, wallet.balance_minor + delta)

            reversal_source = next(
                draft.wallet_id for draft in reversal_drafts if draft.direction == "DEBIT"
            )
            reversal_destination = next(
                draft.wallet_id for draft in reversal_drafts if draft.direction == "CREDIT"
            )
            response_body: dict[str, Any] = {
                "id": reversal_id,
                "type": "reversal",
                "source_wallet_id": reversal_source,
                "destination_wallet_id": reversal_destination,
                "amount_minor": original.amount_minor,
                "currency": original.currency,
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