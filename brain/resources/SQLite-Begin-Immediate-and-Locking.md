
# SQLite BEGIN IMMEDIATE and Locking

## Overview
SQLite supports different transaction modes. BEGIN IMMEDIATE starts a write transaction immediately instead of waiting until the first write operation.

## Important Concepts
- DEFERRED: Does not immediately acquire the write transaction.
- IMMEDIATE: Starts a write transaction immediately.
- EXCLUSIVE: Similar to IMMEDIATE, but restricts readers in non-WAL journal modes.
- BEGIN IMMEDIATE can return SQLITE_BUSY if another write transaction is active.

## How It Works
1. A request executes BEGIN IMMEDIATE.
2. SQLite attempts to start a write transaction.
3. If another writer is active, the request may wait or receive SQLITE_BUSY depending on the busy timeout.
4. Once the transaction starts, the request performs its database operations.
5. The request commits or rolls back.

## Relevance to This Project
The SRS requires all data-changing requests to start with BEGIN IMMEDIATE. This helps prevent two concurrent transfers from independently checking and spending the same wallet balance.

## Related SRS Requirements
- FR-3: Concurrency control.
- FR-2: Atomic transfers.

## Related Notes
- [[SQLite-Transactions]]
- [[SQLite-WAL-Mode]]

## Sources
- SQLite Documentation - Transaction Control
  https://www.sqlite.org/lang_transaction.html
- SQLite Documentation - PRAGMA Statements
  https://www.sqlite.org/pragma.html
