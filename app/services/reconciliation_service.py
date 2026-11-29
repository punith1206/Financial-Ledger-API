from contextlib import closing

from app.domain.reconciliation import (
    LedgerEntrySnapshot,
    ReconciliationReport,
    TransactionSnapshot,
    WalletSnapshot,
    reconcile_ledger,
)
from app.persistence.database import read_transaction
from app.persistence.repositories.ledger_entry_repository import list_entries_by_sequence
from app.persistence.repositories.transaction_repository import list_transactions
from app.persistence.repositories.wallet_repository import list_wallets
from app.providers import DatabaseConnectionProvider


class ReconciliationService:
    def __init__(self, db_provider: DatabaseConnectionProvider) -> None:
        self.db_provider = db_provider

    def reconcile(self) -> ReconciliationReport:
        with closing(self.db_provider.get_connection()) as conn, read_transaction(conn):
            wallets = [
                WalletSnapshot(
                    id=wallet.id,
                    currency=wallet.currency,
                    balance_minor=wallet.balance_minor,
                )
                for wallet in list_wallets(conn)
            ]
            entries = [
                LedgerEntrySnapshot(
                    seq=entry.seq,
                    transaction_id=entry.transaction_id,
                    wallet_id=entry.wallet_id,
                    direction=entry.direction,
                    amount_minor=entry.amount_minor,
                    currency=entry.currency,
                    created_at=entry.created_at,
                    prev_hash=entry.prev_hash,
                    entry_hash=entry.entry_hash,
                )
                for entry in list_entries_by_sequence(conn)
            ]
            transactions = [
                TransactionSnapshot(
                    id=transaction.id,
                    type=transaction.type,
                    amount_minor=transaction.amount_minor,
                    currency=transaction.currency,
                )
                for transaction in list_transactions(conn)
            ]
            return reconcile_ledger(wallets, entries, transactions)