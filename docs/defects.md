# Defect Log – Financial Ledger & Digital Wallet API

This log records defects found during implementation and testing, their fixes, and the regression tests that prevent recurrence.

| ID | Defect | Resolution | Regression test | Status |
|---|---|---|---|---|
| D-001 | Reconciliation checked that the first ledger entry had sequence number 1 but did not detect a later sequence gap. | Reconciliation now checks ledger sequence continuity and reports `HASH_SEQUENCE_GAP` with the expected and actual sequence numbers. Fixed in commit `7d32099` (PR #35). | `tests/test_reconciliation_domain.py::test_reconcile_reports_sequence_gap_even_when_hash_chain_is_valid` | Resolved |

No unresolved defects were recorded in the Stage 3 review.
