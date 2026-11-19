
# SQLite Transactions

## Overview
A database transaction is a group of database operations treated as one logical unit. It ensures that related operations are completed together or rolled back.

## Important Concepts
- BEGIN: Starts a transaction.
- COMMIT: Saves all changes made in the transaction.
- ROLLBACK: Cancels the changes made in the transaction.
- SQLite supports DEFERRED, IMMEDIATE and EXCLUSIVE transaction modes.
- Transactions created using BEGIN and COMMIT cannot be nested.

## How It Works
1. Start a transaction.
2. Perform the required database operations.
3. Commit if all operations succeed.
4. Roll back if an operation fails.

## Relevance to This Project
A wallet transfer must update the source wallet, destination wallet and ledger entries together. If any operation fails, all changes must be rolled back.

## Related SRS Requirements
- FR-1: Atomic wallet initialization.
- FR-2: Atomic transfer operations.
- FR-3: Transaction safety and concurrency.

## Related Notes
- [[SQLite-WAL-Mode]]
- [[SQLite-Begin-Immediate-and-Locking]]
- [[Ledger-Design]]

## Sources
- SQLite Documentation - Transaction Control
  https://www.sqlite.org/lang_transaction.html
