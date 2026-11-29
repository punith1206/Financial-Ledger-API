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

**Status: PASS (server checks blocked by implementation status)**

**Test:** Executed the local project validation workflow on Windows PowerShell.

**Evaluation:**
- Ruff lint: PASS — all checks passed.
- Automated tests: PASS — 2 tests passed.
- Python compilation: PASS — executed `py -m compileall -q src tests`, the Windows Python launcher equivalent of the CI command.
- Server startup: BLOCKED / NOT IMPLEMENTED — application source code and a documented startup command are not available.
- GET /health: BLOCKED / NOT IMPLEMENTED — server is not implemented.

**Observation:** The `python` command is not recognized on this Windows system. The Python launcher `py` is available. The virtual environment executable also completed the compilation check successfully. The skill correctly identified the unimplemented server checks without inventing commands.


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
