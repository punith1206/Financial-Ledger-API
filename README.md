# Financial Ledger & Digital Wallet API

A REST API for managing users, currency wallets and transfers using a double-entry ledger. The API supports idempotent transfers, concurrent transaction safety, immutable ledger entries, transfer reversals and ledger reconciliation.

## Requirements

- Python 3.12 or newer
- Git

## Set up the environment

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

If PowerShell prevents environment activation, run commands through `.\.venv\Scripts\python.exe` instead.

### macOS and Linux

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

## Run checks

From the activated environment at the repository root:

```sh
python -m pytest
python -m ruff check app tests tools
python -m tools.validate_project_docs
python -m compileall -q app tests tools
```

## Run the API locally

Use a new local database file so the application does not open or modify an existing `ledger.db`. SQLite files are ignored by Git.

### Windows (PowerShell)

```powershell
$env:DATABASE_PATH = ".\local-ledger.db"
$env:ADMIN_TOKEN = "replace-with-a-local-only-token"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### macOS and Linux

```sh
export DATABASE_PATH=./local-ledger.db
export ADMIN_TOKEN='replace-with-a-local-only-token'
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Check that the server is running:

- Health: <http://127.0.0.1:8000/health>
- Interactive API documentation: <http://127.0.0.1:8000/docs>
- Live OpenAPI schema: <http://127.0.0.1:8000/openapi.json>

The checked-in API specification is [docs/openapi.json](./docs/openapi.json).

## Run the Streamlit demonstration UI

Install the project dependencies using the setup instructions above. Start the API in one terminal, then start the demonstration UI from the repository root in another:

```sh
python -m streamlit run demo/streamlit_app.py
```

The UI opens at <http://localhost:8501> and connects to `http://127.0.0.1:8000` by
default. Set `LEDGER_API_URL` if the API is running at a different address. Set
`ADMIN_TOKEN` when starting the API to enable reconciliation; enter that local token in the UI when prompted. The UI demonstrates user and wallet creation, transfers, reversals, wallet ledger entries, transfer lookups, and reconciliation. Amounts are entered as integer minor units (paise or cents). Transfer and reversal retries must reuse the same idempotency key.

## Quick API example

Create a user:

```sh
curl -X POST http://127.0.0.1:8000/v1/users -H "Content-Type: application/json" -d '{"name":"Alice","email":"alice@example.test"}'
```

Create a wallet for that user with an opening balance of 10,000 paise (INR 100):

```sh
curl -X POST http://127.0.0.1:8000/v1/wallets -H "Content-Type: application/json" -d '{"user_id":"<alice-user-id>","currency":"INR","opening_balance_minor":10000}'
```

Create a second user and a zero-balance INR wallet by repeating these requests with a different email and user ID. Then transfer 250 paise from Alice to that wallet:

```sh
curl -X POST http://127.0.0.1:8000/v1/transfers -H "Content-Type: application/json" -H "Idempotency-Key: demo-transfer-001" -d '{"source_wallet_id":"<alice-wallet-id>","destination_wallet_id":"<destination-wallet-id>","amount_minor":250,"currency":"INR"}'
```

To safely retry this transfer, send the exact same body with the same `Idempotency-Key`. The API returns the original response with `Idempotent-Replayed: true`; using the key for a different request returns `422`.

Get a wallet balance with `GET /v1/wallets/{wallet_id}`. To reconcile, send `GET /v1/admin/reconciliation` with the `X-Admin-Token` header set to the same local token configured for the server. Never send real credentials to a public or production service.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Liveness check |
| `POST` | `/v1/users` | Create a user |
| `POST` | `/v1/wallets` | Create a wallet and optional opening balance |
| `GET` | `/v1/wallets/{wallet_id}` | Get a wallet and its balance |
| `GET` | `/v1/wallets/{wallet_id}/entries` | List wallet ledger entries; supports `limit` and `offset` |
| `POST` | `/v1/transfers` | Create an idempotent transfer; requires `Idempotency-Key` |
| `GET` | `/v1/transfers/{transfer_id}` | Get a transfer and its ledger entries |
| `POST` | `/v1/transfers/{transfer_id}/reversal` | Reverse a transfer once; requires `Idempotency-Key` |
| `GET` | `/v1/admin/reconciliation` | Reconcile the ledger; requires `X-Admin-Token` |

Supported currencies are INR and USD. All monetary amounts are integer minor units (paise or cents), not decimal values. Invalid request input returns a JSON error with `code` and `message`; transfers that exceed the available balance return `422 INSUFFICIENT_FUNDS`.

## Project structure

- `app/` - FastAPI application, domain logic, services and SQLite persistence
- `tests/` - pytest unit, integration and API tests
- `docs/` - SRS, architecture, design, API specification and project planning
- `brain/` - Project Second Brain, organized using PARA
- `skills/` - Project-specific agent skills
- `.github/workflows/` - GitHub Actions CI

## Team

| Name | Roll number |
|---|---|
| Laksh Chovatiya | BT2024056 |
| Punith M Reddy | IMT2024041 |
| Jadai Sai Rugved | IMT2024051 |
