
# Database Concurrency and Race Conditions

## Overview
Concurrency occurs when multiple operations execute during overlapping periods. A race condition occurs when the result depends on the timing or ordering of these operations.

## Important Concepts
- Multiple clients may access the same wallet simultaneously.
- Concurrent balance checks and updates can cause incorrect results if not properly controlled.
- Database transactions help keep related operations consistent.
- Write locks coordinate concurrent writers.
- Busy timeouts control how long a database waits for a lock.

## How It Works
Consider a wallet with a balance of ₹500.

Two concurrent requests each attempt to transfer ₹400.

If both requests read the balance before either updates it, both may incorrectly conclude that sufficient funds are available.

Transaction locking ensures that the balance check and update are performed safely.

## Relevance to This Project
The API must prevent concurrent transfers from spending the same funds. The SRS requires BEGIN IMMEDIATE, SQLite WAL mode, a 5000 ms busy timeout and balance checks within the write transaction.

## Related SRS Requirements
- FR-3: Concurrency safety.
- FR-2: Atomic transfers.

## Related Notes
- [[SQLite-Transactions]]
- [[SQLite-WAL-Mode]]
- [[SQLite-Begin-Immediate-and-Locking]]
- [[HTTP-Idempotency]]

## Sources
- SQLite Documentation - Transaction Control
  https://www.sqlite.org/lang_transaction.html
- SQLite Documentation - Write-Ahead Logging
  https://www.sqlite.org/wal.html
