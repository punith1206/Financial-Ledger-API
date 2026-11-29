
# Project Instructions

## Project
Financial Ledger & Digital Wallet API

## Source of Truth
- The submitted SRS v1.0 is the authoritative requirements document.
- All implementation, testing, and documentation must follow the SRS.
- Do not introduce features outside the SRS without approval.

## Technology Stack
- Python 3.12+
- FastAPI
- Uvicorn
- SQLite
- Python sqlite3
- Pydantic
- hashlib (SHA-256)
- pytest
- Postman
- Git and GitHub

## Project Structure
- `app/` - Application source code
- `tests/` - Automated tests
- `docs/` - Project documentation and ADRs
- `brain/` - Second Brain using PARA organization
- `skills/` - Project-specific skills
- `.github/workflows/` - CI workflows

## Development Rules
- Store monetary values as integer minor units.
- Never use floating-point values for money.
- Use parameterized SQL queries.
- Use SQLite transactions for data-changing operations.
- Follow the concurrency and idempotency requirements in the SRS.
- Ledger entries and transactions must remain append-only.
- Implement the SHA-256 ledger hash chain as specified in the SRS.
- Keep database operations and API logic understandable and maintainable.
- All data-changing API requests must follow the transaction and locking requirements specified in the SRS.

## Testing Rules
- Use pytest.
- Each test must use a fresh temporary database.
- Test successful operations, invalid inputs, failures, rollback, and concurrency.
- Run tests before submitting changes.

## Git Workflow
- Use feature branches for changes.
- Create GitHub Issues for planned tasks.
- Submit changes through pull requests.
- Review changes before merging into main.
- Keep commits small and meaningful.

## AI-Assisted Development
- Review all AI-generated code and documentation.
- Every team member must understand the changes they contribute to.
- Never share passwords, API keys, or other secrets with AI tools.
- Record significant AI-assisted work in the Second Brain.
