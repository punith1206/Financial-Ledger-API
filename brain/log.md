# Second Brain Activity Log

## 18 November 2026

- Created the Second Brain PARA folder structure.
- Created the project overview note.
- Added the initial project instructions.
- Configured the repository documentation and development dependencies.

## 19 November 2026

- Added five research notes covering SQLite transactions, WAL, locking, double-entry bookkeeping and triggers.
- Used official SQLite documentation and OpenStax as research sources.

## 19 November 2026

- Added five additional research notes covering ledger design, HTTP idempotency, SHA-256, reconciliation and database concurrency.
- Completed the initial set of ten research notes for Stage 1.
- Created ADR-001 documenting the selected Python, FastAPI and SQLite technology stack.

## 20 November 2026

- Improved the HTTP-Idempotency research note: verified idempotent-method semantics against RFC 9110 Section 9.2.2 and separated general HTTP semantics from the SRS-defined Idempotency-Key behaviour.
- Added SRS references (FR-2, FR-3.5, NFR-2, TQ-1, TQ-4) and source titles with URLs.
- Reviewed and improved the Double-Entry Bookkeeping research note against the OpenStax source and SRS v1.0.
- Updated the canonical `Double-Entry-Bookkeeping.md` note with clearer accounting concepts, project relevance and requirement traceability.
- Verified the canonical note against the revised draft and synchronized its content.
- Created the Stage 1 review note.
- Recorded repository setup, CI fixes and collaboration progress.
- Started final Stage 1 verification.

## 26 November 2026

- Merged the Stage 2 architecture, database design, and UML/agent-skill work through PRs #10, #11 and #12.
- Updated the architecture and database documentation, traceability matrix and diagrams after review.
- Recorded Stage 2 completion and remaining implementation work in the project tracking notes.
- Skill evaluations remain pending.

## 26 November 2026

- Evaluated the `brain-ingest` skill on SQLite read transactions and snapshot consistency.
- Added `brain/resources/SQLite-Read-Transactions-and-Snapshot-Consistency.md` using official SQLite documentation.
- Connected the note to FR-5.1–FR-5.6, FR-3.1–FR-3.3 and relevant testing requirements, with particular focus on the single read transaction required by FR-5.6.
- Added the note to `brain/index.md`.

- Evaluated the `brain-refine` skill on `SQLite-Read-Transactions-and-Snapshot-Consistency.md`.
- Inspected `AGENTS.md`, the Brain index and activity log, the target note, and the supplied SQLite/concurrency/reconciliation related notes; checked the target note's wikilinks against the supplied note filenames.
- Confirmed that the target note's snapshot-consistency and single-read-transaction explanation is distinct from the broader transaction, WAL, locking and reconciliation notes; no genuine duplicate warranted merging, and no notes were moved.
- Found no broken wikilinks in the target note. Its existing index entry and location under `brain/resources/` remain correct, so `brain/index.md` required no change.
- Checked the note against SRS v1.0, especially FR-5.6 and the complementary write-path requirements FR-3.1–FR-3.3; no conflict was identified. Unique technical details and SQLite source links were preserved.
- No pull request was created: the supplied materials did not include a Git working repository or remote/branch context.
- Evaluated the `brain-query` skill against the Financial Ledger & Digital Wallet API SRS and relevant Brain notes; the response correctly used the authoritative requirements and references.
- Evaluated the `local-check` skill; Ruff, pytest and compile checks passed. Server startup and GET /health were correctly marked BLOCKED because implementation has not started.
- Completed all four Stage 2 skill evaluations required by TQ-7. Recorded results in `docs/skill-evaluation.md`.

## 29 November 2026

- Added the `simulate-transfer` skill for SRS SK-1 and listed it in `brain/index.md`.
- Evaluated `simulate-transfer` against an isolated temporary SQLite database: health, wallet initialization, idempotent replay, concurrent spending and reconciliation all passed.
- Recorded the TQ-7 evaluation in `docs/skill-evaluation.md`; stopped the local server and removed the temporary database after the run.
- Reviewed implementation PRs #32-#36: all are merged, have an approved review and passed their GitHub Actions test check.
- Ran the current project checks: 82 pytest tests passed, Ruff passed, project documentation validation passed, compilation passed and `git diff --check` passed.
- Recorded the Stage 3 implementation review and D-001 reconciliation defect resolution in `brain/projects/Stage-3-Review.md`.
- Re-ran the `local-check` skill on Ubuntu Linux: Ruff, compilation, project documentation validation, 82 pytest tests, server startup and `GET /health` all passed. Replaced the stale Stage 2 evaluation in `docs/skill-evaluation.md`.
- Corrected the application source directory in `AGENTS.md` from `src/` to `app/`.
- Added `docs/testing/test-plan.md` with the test strategy, CI plan, TQ-1 to TQ-9 mapping and results.
- Updated the traceability matrix and Stage 3 notes after PR #38 merged.
- Added [[ADR-003-concurrency-control]] and [[ADR-004-idempotency-and-ledger-hash-chain]], citing the concurrency, idempotency and hashing research notes.

## 2 December 2026

- Added a separate Streamlit demonstration client that uses the existing FastAPI endpoints; no ledger or transaction logic was moved into the UI.
- Updated the README, architecture, test plan, changelog and CI so the demo is documented and its Python files are linted and compiled.
- Added `docs/defects.md` as the canonical TQ-8 defect log and linked it from the test plan.
