# ADR-003: Concurrency Control Decision

## Status
Accepted

## Date
29 November 2026

## Context

Several requests can change the same wallet at the same time. If two transfers each read a balance of 500 and each spend 400, a plain read-then-write approach could let both succeed and corrupt the balance. The same risk applies to two retries of one request that both pass an idempotency check before either has stored its key.

The SRS requires that simultaneous debits never exceed a wallet's balance (FR-3.4) and that concurrent requests using the same idempotency key create exactly one transfer (FR-3.5). The requirements also specify the mechanism: `BEGIN IMMEDIATE` for every data-changing request (FR-3.1), the balance check and update inside that same transaction (FR-3.2), WAL mode with a 5000 ms busy timeout (FR-3.3) and one database connection per request (FR-3.6).

This ADR records the reasoning behind that design. It was implemented in the foundation and transfer work (PR #32 and PR #34).

## Decision

All data-changing requests use SQLite write transactions started with `BEGIN IMMEDIATE`:

1. **Write transactions:** `write_transaction()` in `app/persistence/database.py` runs `BEGIN IMMEDIATE`, so a request takes SQLite's write lock before it reads anything. Only one writer can be active at a time; others wait.
2. **Check and update together:** The idempotency lookup, balance check, ledger entry inserts, balance updates and idempotency record are all done inside that one transaction (`TransferService`). A second request cannot read a balance that another request is about to change.
3. **Same-key requests:** The idempotency lookup runs inside the same write transaction, so concurrent requests with one key are serialised. The first creates the transfer; the others find the stored response.
4. **One connection per request:** Each request opens its own connection and closes it afterwards. Connections are never shared between requests.
5. **WAL mode and busy timeout:** Each connection enables `PRAGMA journal_mode = WAL` and a 5000 ms busy timeout, so readers are not blocked by a writer and writers wait briefly instead of failing at once.
6. **Busy handling:** If the lock cannot be obtained within the timeout, the request is rolled back, nothing is written, and the API returns `503 DATABASE_BUSY` with `Retry-After: 1`.
7. **Reads:** Read-only requests such as reconciliation use a plain `BEGIN` read transaction so they see one consistent snapshot.
8. **Failure handling:** Any error inside the transaction triggers a rollback, so no half-finished transfer remains.

## Alternatives Considered

### Option 1: BEGIN IMMEDIATE with WAL and a busy timeout
- Uses only built-in SQLite features.
- Requires no extra services.
- Serialises writers, which is slower under heavy load but is correct and simple.

### Option 2: Deferred transactions (`BEGIN`) with retry on conflict
- The write lock is taken only at the first write, so two requests can both read the same balance first, and one then fails with a lock error after doing work.
- Needs retry logic and makes the balance check harder to reason about.

### Option 3: Application-level locks (for example a Python lock per wallet)
- Only protects requests inside one process.
- Does not protect against multiple Uvicorn workers or other processes using the same database file.

### Option 4: Optimistic concurrency (a version column checked at update time)
- Needs retry handling and extra columns.
- Adds complexity without being needed for a single-node SQLite design.

### Option 5: A client-server database or a distributed lock service
- Provides row-level locking and scales further.
- Adds operational overhead that the project statement explicitly asks to avoid ("zero configuration").

## Reason for Selection

`BEGIN IMMEDIATE` makes the safe behaviour the default: whoever holds the write lock sees the latest committed balances and cannot be overtaken until they commit or roll back. This satisfies FR-3.1 to FR-3.6 with built-in SQLite behaviour, keeps the code easy to read and test, and fits ADR-001 (SQLite) and ADR-002 (a layered monolith in which a financial operation stays in one transaction).

## Consequences

### Positive Consequences
- Overdrawing a wallet through simultaneous requests is prevented.
- Exactly one transfer is created per idempotency key, even when requests arrive together.
- No half-finished transfers after errors or crashes.
- Reads do not block writes, and writes do not block reads (WAL).
- No extra infrastructure.

### Negative Consequences
- Writers are serialised, so write throughput is limited. This is acceptable because NFR-1 sets no performance target.
- Under heavy contention a request can time out and the client must retry (`503` with `Retry-After`).
- WAL mode requires all processes to run on the same host, so the design does not scale across machines.

## Verification

- `tests/test_database.py`: commit and rollback, consistent read snapshot, and a real two-connection lock timeout that returns `503 DATABASE_BUSY` with `Retry-After`.
- `tests/test_transfer_concurrency.py`: concurrent requests with the same key create one transfer; concurrent spends cannot overdraw a wallet.
- `tests/test_e2e_flow.py` and `tests/test_reversal_integrity.py`: concurrent spends and concurrent reversals through the API.
- `tests/test_transfer_service.py`: every write rolls back when a step in a transfer fails.

## References

- [[SQLite-Begin-Immediate-and-Locking]]
- [[SQLite-WAL-Mode]]
- [[Database-Concurrency-and-Race-Conditions]]
- [[SQLite-Transactions]]

## Related Requirements

- FR-2: Idempotent Transfers
- FR-3: Concurrent Balance Mutability (FR-3.1 to FR-3.6)
- NFR-2: Money moves only through balanced transactions
- NFR-7: Reliability after a crash