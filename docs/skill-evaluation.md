# Skill Evaluation - TQ-7

## 1. brain-query

**Status: PASS**

**Test:** Asked the skill to explain how ledger reconciliation verifies financial ledger correctness using SRS v1.0 and existing Brain notes.

**Evaluation:**
- Correctly identified debit-credit equality checks.
- Explained wallet balance verification.
- Explained SHA-256 hash-chain verification.
- Identified admin authorization and read transaction requirements.
- Included relevant SRS requirement IDs.
- Provided references to Brain notes and SRS sections.
- Distinguished specified requirements from implementation status.

**Observation:** Specific implementation details, such as the admin-token environment variable, should be checked against the authoritative SRS.

## 2. brain-ingest

**Status: PASS**

**Test:** Researched SQLite Read Transactions and Snapshot Consistency.

**Evaluation:**
- Created a research note with all seven required sections.
- Used four official SQLite documentation sources.
- Connected the research to FR-5.6 and related SRS requirements.
- Added relevant Obsidian wikilinks.
- Updated brain/index.md and brain/log.md.

**Observation:** Generated files were reviewed and copied into the actual repository.


## 3. brain-refine

**Status: PASS (PR step pending)**

**Test:** Reviewed and refined the SQLite Read Transactions and Snapshot Consistency note.

**Evaluation:**
- Inspected repository guidance, Brain index, activity log and related notes.
- Compared overlapping concepts and determined that no merge or movement was necessary.
- Verified the target note's five related-note wikilinks.
- Preserved unique technical information.
- Checked consistency with SRS v1.0, particularly FR-5.6.
- Confirmed that no index update was necessary.
- Recorded the activity in brain/log.md.

**Observation:** The pull-request requirement could not be completed in the evaluation environment. Full repository-wide link verification was also outside the supplied file set.


## 4. local-check

**Status: PASS**

**Test:** Executed the local project validation workflow on 29 November 2026 on Ubuntu Linux (Python 3.12.3, pytest 8.4.2) from the repository root, using a throwaway SQLite database (`check-ledger.db`) and a throwaway admin token.

**Evaluation:**
- Ruff lint (`python3 -m ruff check app tests tools`): PASS — all checks passed.
- Python compilation (`python3 -m compileall -q app tests tools`): PASS — no errors.
- Project documentation validation (`python3 -m tools.validate_project_docs`): PASS — validated 5 skills and 17 Brain notes.
- Automated tests (`python3 -m pytest`): PASS — 82 passed, 1 non-blocking Starlette/httpx deprecation warning.
- Server startup (`python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`): PASS — application startup completed.
- `GET /health`: PASS — HTTP 200 OK.
- Cleanup: PASS — server stopped and the temporary database was not retained.

**Observation:** This re-run replaces the Stage 2 evaluation, in which server checks were BLOCKED because the application was not yet implemented. No write endpoints were called and the admin token was not included in the output.


## 5. simulate-transfer

**Status: PASS**

**Test:** Executed the SK-1 workflow against a local Uvicorn server using a fresh temporary SQLite database, unique test users, and a throwaway admin token.

**Evaluation:**
- `GET /health`: PASS — HTTP 200.
- Wallet setup: PASS — source started at 1,000 minor units and destination at 0.
- Idempotency: PASS — initial transfer and exact replay both returned HTTP 201; replay included `Idempotent-Replayed: true`; replay added no wallet ledger entries.
- Concurrency: PASS — two concurrent 600-unit spends produced one HTTP 201 and one HTTP 422 `INSUFFICIENT_FUNDS`.
- Final balances: PASS — source 300 and destination 700 minor units.
- Reconciliation: PASS — status PASS, 4 wallets and 6 ledger entries checked, no problems.
- Cleanup: PASS — server stopped and the temporary database directory was removed.

**Observation:** The run used only isolated local test data. The admin token was not included in the evaluation output.
