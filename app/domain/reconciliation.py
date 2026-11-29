from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from app.domain.ledger import GENESIS_PREV_HASH, compute_entry_hash

ReconciliationStatus = Literal["PASS", "FAIL"]


@dataclass(frozen=True)
class WalletSnapshot:
    id: str
    currency: str
    balance_minor: int


@dataclass(frozen=True)
class LedgerEntrySnapshot:
    seq: int
    transaction_id: str
    wallet_id: str
    direction: str
    amount_minor: int
    currency: str
    created_at: str
    prev_hash: str
    entry_hash: str


@dataclass(frozen=True)
class TransactionSnapshot:
    id: str
    type: str
    amount_minor: int
    currency: str


@dataclass(frozen=True)
class ReconciliationProblem:
    code: str
    message: str
    wallet_id: str | None = None
    transaction_id: str | None = None
    entry_seq: int | None = None
    currency: str | None = None
    expected: int | str | None = None
    actual: int | str | None = None


@dataclass(frozen=True)
class ReconciliationReport:
    status: ReconciliationStatus
    wallets_checked: int
    entries_checked: int
    problems: tuple[ReconciliationProblem, ...]


def reconcile_ledger(
    wallets: Sequence[WalletSnapshot],
    entries: Sequence[LedgerEntrySnapshot],
    transactions: Sequence[TransactionSnapshot] | None = None,
) -> ReconciliationReport:
    problems: list[ReconciliationProblem] = []
    wallet_by_id = {wallet.id: wallet for wallet in wallets}
    wallet_net: dict[str, int] = defaultdict(int)
    currency_wallet_totals: dict[str, int] = defaultdict(int)
    currency_debits: dict[str, int] = defaultdict(int)
    currency_credits: dict[str, int] = defaultdict(int)
    transaction_totals: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])

    for wallet in wallets:
        currency_wallet_totals[wallet.currency] += wallet.balance_minor

    for entry in entries:
        if entry.amount_minor <= 0:
            problems.append(
                ReconciliationProblem(
                    code="INVALID_ENTRY_AMOUNT",
                    message="Ledger entry amount must be positive.",
                    transaction_id=entry.transaction_id,
                    entry_seq=entry.seq,
                    expected="positive integer",
                    actual=entry.amount_minor,
                )
            )

        if entry.direction not in ("DEBIT", "CREDIT"):
            problems.append(
                ReconciliationProblem(
                    code="INVALID_ENTRY_DIRECTION",
                    message="Ledger entry direction must be DEBIT or CREDIT.",
                    transaction_id=entry.transaction_id,
                    entry_seq=entry.seq,
                    expected="DEBIT or CREDIT",
                    actual=entry.direction,
                )
            )
            continue

        wallet = wallet_by_id.get(entry.wallet_id)
        if wallet is None:
            problems.append(
                ReconciliationProblem(
                    code="WALLET_NOT_FOUND",
                    message="Ledger entry references a wallet that does not exist.",
                    wallet_id=entry.wallet_id,
                    transaction_id=entry.transaction_id,
                    entry_seq=entry.seq,
                )
            )
        elif wallet.currency != entry.currency:
            problems.append(
                ReconciliationProblem(
                    code="WALLET_CURRENCY_MISMATCH",
                    message="Ledger entry currency does not match its wallet currency.",
                    wallet_id=entry.wallet_id,
                    transaction_id=entry.transaction_id,
                    entry_seq=entry.seq,
                    expected=wallet.currency,
                    actual=entry.currency,
                )
            )

        transaction_total = transaction_totals[(entry.transaction_id, entry.currency)]
        if entry.direction == "DEBIT":
            currency_debits[entry.currency] += entry.amount_minor
            transaction_total[0] += entry.amount_minor
            wallet_net[entry.wallet_id] -= entry.amount_minor
        else:
            currency_credits[entry.currency] += entry.amount_minor
            transaction_total[1] += entry.amount_minor
            wallet_net[entry.wallet_id] += entry.amount_minor

    if transactions is not None:
        transaction_by_id = {transaction.id: transaction for transaction in transactions}
        entry_transaction_ids = {entry.transaction_id for entry in entries}
        for transaction_id in sorted(entry_transaction_ids - transaction_by_id.keys()):
            problems.append(
                ReconciliationProblem(
                    code="TRANSACTION_NOT_FOUND",
                    message="Ledger entry references a transaction that does not exist.",
                    transaction_id=transaction_id,
                )
            )
        for transaction_id in sorted(transaction_by_id.keys() - entry_transaction_ids):
            problems.append(
                ReconciliationProblem(
                    code="TRANSACTION_WITHOUT_ENTRIES",
                    message="Transaction has no ledger entries.",
                    transaction_id=transaction_id,
                )
            )

    for currency in sorted(set(currency_debits) | set(currency_credits)):
        debits = currency_debits[currency]
        credits = currency_credits[currency]
        if debits != credits:
            problems.append(
                ReconciliationProblem(
                    code="UNBALANCED_LEDGER",
                    message="Ledger debits and credits do not balance for this currency.",
                    currency=currency,
                    expected=debits,
                    actual=credits,
                )
            )

    for (transaction_id, currency), (debits, credits) in sorted(transaction_totals.items()):
        if debits != credits:
            problems.append(
                ReconciliationProblem(
                    code="UNBALANCED_TRANSACTION",
                    message="Transaction debits and credits do not balance.",
                    transaction_id=transaction_id,
                    currency=currency,
                    expected=debits,
                    actual=credits,
                )
            )

    for wallet in wallets:
        expected_balance = wallet_net[wallet.id]
        if wallet.balance_minor != expected_balance:
            problems.append(
                ReconciliationProblem(
                    code="WALLET_BALANCE_MISMATCH",
                    message="Stored wallet balance does not match its ledger entries.",
                    wallet_id=wallet.id,
                    currency=wallet.currency,
                    expected=expected_balance,
                    actual=wallet.balance_minor,
                )
            )

    for currency, total_balance in sorted(currency_wallet_totals.items()):
        if total_balance != 0:
            problems.append(
                ReconciliationProblem(
                    code="CURRENCY_BALANCE_MISMATCH",
                    message="Wallet balances do not sum to zero for this currency.",
                    currency=currency,
                    expected=0,
                    actual=total_balance,
                )
            )

    ordered_entries = sorted(entries, key=lambda entry: entry.seq)
    expected_sequence = 1
    for entry in ordered_entries:
        if entry.seq != expected_sequence:
            problems.append(
                ReconciliationProblem(
                    code="HASH_SEQUENCE_GAP",
                    message="Ledger entry sequence numbers must be continuous from 1.",
                    transaction_id=entry.transaction_id,
                    entry_seq=entry.seq,
                    expected=expected_sequence,
                    actual=entry.seq,
                )
            )
            break
        expected_sequence += 1

    expected_prev_hash = GENESIS_PREV_HASH
    hash_chain_problem_found = False
    for entry in ordered_entries:
        if hash_chain_problem_found:
            break
        if entry.prev_hash != expected_prev_hash:
            problems.append(
                ReconciliationProblem(
                    code="HASH_LINK_MISMATCH",
                    message="Ledger entry does not link to the previous entry hash.",
                    transaction_id=entry.transaction_id,
                    entry_seq=entry.seq,
                    expected=expected_prev_hash,
                    actual=entry.prev_hash,
                )
            )
            hash_chain_problem_found = True
            continue

        expected_hash = compute_entry_hash(
            prev_hash=expected_prev_hash,
            transaction_id=entry.transaction_id,
            wallet_id=entry.wallet_id,
            direction=entry.direction,
            amount_minor=entry.amount_minor,
            currency=entry.currency,
            created_at=entry.created_at,
        )
        if entry.entry_hash != expected_hash:
            problems.append(
                ReconciliationProblem(
                    code="ENTRY_HASH_MISMATCH",
                    message="Ledger entry hash does not match its contents.",
                    transaction_id=entry.transaction_id,
                    entry_seq=entry.seq,
                    expected=expected_hash,
                    actual=entry.entry_hash,
                )
            )
            hash_chain_problem_found = True
            continue
        expected_prev_hash = entry.entry_hash

    return ReconciliationReport(
        status="FAIL" if problems else "PASS",
        wallets_checked=len(wallets),
        entries_checked=len(entries),
        problems=tuple(problems),
    )