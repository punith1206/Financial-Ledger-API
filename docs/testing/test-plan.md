# Test Plan and Results – Financial Ledger & Digital Wallet API

This document describes how the project is tested, how the tests run in CI, and the results at the Stage 3 submission. It covers SRS testing requirements TQ-1 to TQ-9 and the security testing requirements.

## 1. Test Strategy

- **Framework:** pytest. Tests are under `tests/`.
- **Isolation (TQ-5, NFR-8):** every test uses a fresh temporary SQLite database file created from pytest's `tmp_path` (see `tests/conftest.py`). No test shares or reuses a database, and the developer's `ledger.db` is never touched.
- **Layers:** unit tests (pure domain logic), integration tests (database transactions, rollback, triggers) and end-to-end tests through the HTTP API using FastAPI's `TestClient`.
- **Concurrency tests** use real threads with a barrier so requests start at the same moment.
- **Maintenance (TQ-8):** tests are updated whenever behaviour changes, and each significant defect receives a regression test.

## 2. CI Plan (TQ-5)

GitHub Actions (`.github/workflows/ci.yml`) runs on every push to any branch and on every pull request to `main`. The steps, in order:

1. Checkout with full history.
2. Secret scan of the full Git history (gitleaks).
3. Install dependencies from `requirements-dev.txt`.
4. Validate every `SKILL.md` (frontmatter and naming) and every Brain note (structure and wikilinks) with `python -m tools.validate_project_docs`.
5. Lint with Ruff (`ruff check app tests tools demo`).
6. Run the full pytest suite against isolated temporary databases.
7. Compile application, test, tool and demo Python files (`python -m compileall -q app tests tools demo`).

Pull requests require at least one review before merging.

## 3. Requirement-to-Test Mapping

| Requirement | Test files and what they cover |
|---|---|
| TQ-1 Unit tests | `test_domain_rules.py` (ID, currency, amount and idempotency-key validation; balance rules; double-entry builders), `test_ledger_hashing.py` (hash chain, canonical request fingerprint), `test_reconciliation_domain.py` (reconciliation logic) |
| TQ-2 Integration, rollback | `test_database.py` (commit/rollback, read snapshot, 503 on lock timeout), `test_transfer_service.py` (every write rolls back when the balance update fails; insufficient funds writes nothing), `test_idempotency_repository.py` (key record rolls back with its transaction), `test_schema.py` (constraints and triggers) |
| TQ-3 End-to-end, FR-1 | `test_users.py`, `test_wallets.py`, `test_startup.py` |
| TQ-3 End-to-end, FR-2 | `test_transfers_api.py`, `test_transfer_service.py` |
| TQ-3 End-to-end, FR-3 | `test_transfer_concurrency.py`, `test_e2e_flow.py` |
| TQ-3 End-to-end, FR-4 | `test_schema.py` (immutability triggers), `test_reversal_integrity.py`, `test_transfers_api.py` (reversals) |
| TQ-3 End-to-end, FR-5 | `test_reconciliation_api.py`, `test_e2e_flow.py` |
| TQ-4 Negative tests | Insufficient funds: `test_transfers_api.py`, `test_transfer_service.py`, `test_e2e_flow.py`. Negative, zero, fractional and non-numeric amounts, and malformed IDs: `test_domain_rules.py`, `test_wallets.py`, `test_transfers_api.py`, `test_users.py`. Bad idempotency keys and payloads: `test_transfers_api.py`. Race safety: `test_transfer_concurrency.py`, `test_e2e_flow.py`, `test_reversal_integrity.py` |
| TQ-5 Isolated CI database | `tests/conftest.py` (temporary database per test) and the CI workflow |
| TQ-6 Integer money | `test_domain_rules.py::test_double_entry_builders_zero_sum_and_integer_precision` (1,000 transfers of 1 minor unit add up exactly) |
| TQ-7 Skill evaluations | `docs/skill-evaluation.md` |
| TQ-8 Regression tests | [Defect log](../defects.md) |
| TQ-9 Tamper test | `test_e2e_flow.py` (drops the immutability trigger, alters a ledger row, and expects reconciliation FAIL naming the first broken entry; also a tampered wallet balance), `test_reconciliation_domain.py` |

### Security testing

| Area | Coverage |
|---|---|
| Input validation (NFR-4) | Malformed IDs, invalid amounts, currencies and idempotency keys are rejected in `test_domain_rules.py`, `test_users.py`, `test_wallets.py` and `test_transfers_api.py` |
| Negative amounts (NFR-2) | Rejected at validation and by database constraints (`test_domain_rules.py`, `test_schema.py`, `test_wallets.py`) |
| Amount upper limit (NFR-3) | `test_domain_rules.py`, `test_wallets.py` |
| Admin authorization (FR-5.1) | `test_reconciliation_api.py` (missing, wrong and unconfigured token return 401) |
| No ledger edit or delete (FR-4.2) | `test_reversal_integrity.py::test_api_has_no_ledger_edit_or_delete_routes` |
| No internal details in errors (NFR-6) | `test_app_setup.py` (unexpected errors return a generic `INTERNAL_ERROR`) |
| Secret scanning | gitleaks in CI over the full history |

## 4. Results at Stage 3 Submission

Run on 29 November 2026 (Ubuntu Linux, Python 3.12.3):

| Check | Result |
|---|---|
| `pytest` | 82 passed, 1 non-blocking Starlette/httpx deprecation warning |
| `ruff check app tests tools` | Passed |
| `python -m tools.validate_project_docs` | Passed (5 skills, 17 Brain notes) |
| `python -m compileall -q app tests tools` | Passed |
| GitHub Actions on pull requests and `main` | Passing |
| Skill evaluations (TQ-7) | All five skills PASS; see `docs/skill-evaluation.md` |

## 5. Defect Log and Regression Tests (TQ-8)

The canonical defect log, including resolution details and regression-test references, is maintained in [docs/defects.md](../defects.md).

## 6. Known Limitations

- The test client emits a Starlette/httpx deprecation warning; it does not affect results.
- The Streamlit UI is a local demonstration client, not a production frontend or authentication boundary.

## 7. Streamlit Demonstration UI Verification

The UI is a separate client for the existing API. Its verification covers:

- Streamlit app startup and initial page render.
- User and wallet creation.
- Transfer creation and reversal using idempotency keys.
- Wallet balance and ledger-entry display, transfer lookup, and reconciliation.
- API error display and local admin-token entry without hardcoding the token in the UI.

On 2 December 2026, the app was exercised through a temporary local API and isolated SQLite database. The automated Streamlit flow passed user and wallet creation, transfer, reversal and reconciliation. No production service or real credentials were used.
