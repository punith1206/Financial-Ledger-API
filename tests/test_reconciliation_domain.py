from dataclasses import replace

from app.domain.ledger import GENESIS_PREV_HASH, compute_entry_hash
from app.domain.reconciliation import (
    LedgerEntrySnapshot,
    WalletSnapshot,
    reconcile_ledger,
)

CREATED_AT = "2026-11-27T15:00:00+00:00"


def _wallets() -> tuple[WalletSnapshot, ...]:
    return (
        WalletSnapshot(id="system-inr", currency="INR", balance_minor=-100),
        WalletSnapshot(id="alice-inr", currency="INR", balance_minor=75),
        WalletSnapshot(id="bob-inr", currency="INR", balance_minor=25),
    )


def _entries() -> tuple[LedgerEntrySnapshot, ...]:
    drafts = (
        ("opening-1", "system-inr", "DEBIT", 100),
        ("opening-1", "alice-inr", "CREDIT", 100),
        ("transfer-1", "alice-inr", "DEBIT", 25),
        ("transfer-1", "bob-inr", "CREDIT", 25),
    )
    result = []
    previous_hash = GENESIS_PREV_HASH
    for sequence, (transaction_id, wallet_id, direction, amount) in enumerate(drafts, start=1):
        entry_hash = compute_entry_hash(
            prev_hash=previous_hash,
            transaction_id=transaction_id,
            wallet_id=wallet_id,
            direction=direction,
            amount_minor=amount,
            currency="INR",
            created_at=CREATED_AT,
        )
        result.append(
            LedgerEntrySnapshot(
                seq=sequence,
                transaction_id=transaction_id,
                wallet_id=wallet_id,
                direction=direction,
                amount_minor=amount,
                currency="INR",
                created_at=CREATED_AT,
                prev_hash=previous_hash,
                entry_hash=entry_hash,
            )
        )
        previous_hash = entry_hash
    return tuple(result)


def _rechain(entries: tuple[LedgerEntrySnapshot, ...]) -> tuple[LedgerEntrySnapshot, ...]:
    result = []
    previous_hash = GENESIS_PREV_HASH
    for entry in entries:
        entry_hash = compute_entry_hash(
            prev_hash=previous_hash,
            transaction_id=entry.transaction_id,
            wallet_id=entry.wallet_id,
            direction=entry.direction,
            amount_minor=entry.amount_minor,
            currency=entry.currency,
            created_at=entry.created_at,
        )
        rechained = replace(entry, prev_hash=previous_hash, entry_hash=entry_hash)
        result.append(rechained)
        previous_hash = entry_hash
    return tuple(result)


def test_reconcile_clean_ledger_passes() -> None:
    report = reconcile_ledger(_wallets(), _entries())

    assert report.status == "PASS"
    assert report.wallets_checked == 3
    assert report.entries_checked == 4
    assert report.problems == ()


def test_reconcile_reports_unbalanced_transaction() -> None:
    entries = list(_entries())
    entries[3] = replace(entries[3], amount_minor=20)

    report = reconcile_ledger(_wallets(), _rechain(tuple(entries)))

    assert report.status == "FAIL"
    assert any(
        problem.code == "UNBALANCED_TRANSACTION"
        and problem.transaction_id == "transfer-1"
        and problem.expected == 25
        and problem.actual == 20
        for problem in report.problems
    )


def test_reconcile_reports_wallet_balance_mismatch() -> None:
    wallets = (*_wallets()[:2], replace(_wallets()[2], balance_minor=24))

    report = reconcile_ledger(wallets, _entries())

    assert report.status == "FAIL"
    assert any(
        problem.code == "WALLET_BALANCE_MISMATCH"
        and problem.wallet_id == "bob-inr"
        and problem.expected == 25
        and problem.actual == 24
        for problem in report.problems
    )


def test_reconcile_reports_tampered_entry_hash() -> None:
    entries = list(_entries())
    entries[1] = replace(entries[1], entry_hash="f" * 64)

    report = reconcile_ledger(_wallets(), tuple(entries))

    assert report.status == "FAIL"
    assert report.problems[0].code == "ENTRY_HASH_MISMATCH"
    assert report.problems[0].entry_seq == 2


def test_reconcile_reports_first_broken_hash_link() -> None:
    entries = list(_entries())
    entries[2] = replace(entries[2], prev_hash="f" * 64)

    report = reconcile_ledger(_wallets(), tuple(entries))

    assert report.status == "FAIL"
    assert report.problems[0].code == "HASH_LINK_MISMATCH"
    assert report.problems[0].entry_seq == 3


def test_reconcile_reports_sequence_gap_even_when_hash_chain_is_valid() -> None:
    entries = list(_entries())
    entries[3] = replace(entries[3], seq=20)

    report = reconcile_ledger(_wallets(), tuple(entries))

    assert report.status == "FAIL"
    sequence_problems = [
        problem for problem in report.problems if problem.code == "HASH_SEQUENCE_GAP"
    ]
    assert len(sequence_problems) == 1
    assert sequence_problems[0].entry_seq == 20
    assert sequence_problems[0].expected == 4
    assert sequence_problems[0].actual == 20