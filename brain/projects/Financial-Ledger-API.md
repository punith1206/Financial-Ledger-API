
# Financial Ledger & Digital Wallet API

## Project Overview

A REST API for managing digital wallets and financial transactions using a double-entry ledger.

## Main Requirements

- Wallet initialization
- Idempotent transfers
- Concurrent transaction safety
- Immutable audit trail and reversals
- Ledger reconciliation

## Technology Stack

- Python 3.12+
- FastAPI
- SQLite
- Python sqlite3
- Pydantic
- Uvicorn
- pytest
- Streamlit (local demonstration client)

## Current Status

- Stage 1: Completed.
- Stage 2: Architecture and design completed and merged.
- Stage 3: Core implementation and OpenAPI documentation completed and merged through PRs #32-#36.
- Stage 3 review and defect log: Recorded in [[Stage-3-Review]] and merged in PR #38.
- Stage 3 closeout (simulate-transfer skill, documentation validation and CI checks): merged in PR #38.
- Streamlit demonstration UI: implemented as a separate client of the existing API.
- Stage 4 live demonstration, final review and release deliverables remain.
- Required skill evaluations: Recorded under TQ-7, including the SK-1 evaluation.

## Related Documents

- `docs/SRS_Document.pdf`
- `docs/architecture/`
- `docs/design/database-design.md`
- `docs/diagrams/`
- `docs/development-plan.md`
- `docs/planning/traceability-matrix.md`
- [[Stage-3-Review]]
- [[ADR-001-technology-stack]]
- [[ADR-002-architecture-style]]
- [[Stage-1-Review]]
- [[Stage-2-Review]]