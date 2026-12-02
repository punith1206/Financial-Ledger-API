# Changelog

All notable changes to the Financial Ledger & Digital Wallet API are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.1.0] - 2026-12-02

### Added

- **Streamlit demonstration UI:** added a separate client for creating users and wallets, making and reversing transfers, viewing wallet ledger entries and balances, looking up transfers, and running reconciliation through the existing API.

## [1.0.0] - 2026-11-29

### Added

- **Users and wallets (FR-1):** create users with unique emails, create wallets per currency (INR, USD) with an optional opening balance recorded as balanced ledger entries, read wallet balances and list ledger entries newest first with pagination (PR #32, PR #33).
- **Idempotent transfers (FR-2):** `POST /v1/transfers` requires an `Idempotency-Key`; retries return the stored response with `Idempotent-Replayed: true`, and reusing a key for a different request returns 422. `GET /v1/transfers/{id}` returns a transfer with its ledger entries (PR #34).
- **Concurrency safety (FR-3):** every data-changing request runs in a `BEGIN IMMEDIATE` transaction with WAL mode and a default 5000 ms busy timeout, configurable through `SQLITE_BUSY_TIMEOUT_MS`; lock timeouts return `503` with `Retry-After` (PR #32, PR #34).
- **Immutable audit trail (FR-4):** database triggers block updates and deletes of ledger records; corrections are recorded as reversals through `POST /v1/transfers/{id}/reversal`, allowed once per transfer; a SHA-256 hash chain covers every ledger entry (PR #32, PR #33, PR #35).
- **Ledger reconciliation (FR-5):** `GET /v1/admin/reconciliation`, protected by an admin token, checks that debits equal credits, that wallet balances match the ledger and that the hash chain is intact, and reports the first broken entry (PR #35).
- **API documentation (SRS §2.6):** OpenAPI specification in `docs/openapi.json`, interactive docs at `/docs`, and a README with setup and usage instructions (PR #36, PR #38).
- **Agent skills:** `brain-ingest`, `brain-refine`, `brain-query`, `local-check` and `simulate-transfer`, with evaluations recorded in `docs/skill-evaluation.md` (PR #12, PR #38).
- **Second Brain:** a PARA-organised Obsidian vault with research notes, stage reviews and AI-session notes, plus `AGENTS.md`.
- **Design and decisions:** SRS, architecture and design documents, UML and ER diagrams, and ADR-001 to ADR-004.
- **Testing:** pytest suite with a fresh temporary database per test, covering unit, integration, end-to-end, negative, concurrency and tamper tests; the test plan is in `docs/testing/test-plan.md`.
- **Project documentation validation:** `tools/validate_project_docs.py` checks every `SKILL.md` and every Brain note (PR #38).
- **Continuous integration:** GitHub Actions runs on pushes to any branch and pull requests targeting `main`: secret scanning of the Git history, validation of skills and Brain notes, Ruff linting, the full test suite and Python compilation (PR #12, PR #38).