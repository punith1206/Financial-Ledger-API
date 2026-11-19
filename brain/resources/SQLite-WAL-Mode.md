
# SQLite Write-Ahead Logging (WAL)

## Overview
Write-Ahead Logging (WAL) is a SQLite journaling mode in which database changes are first written to a separate WAL file instead of directly modifying the main database file.

## Important Concepts
- WAL file stores database changes.
- COMMIT records a completed transaction in the WAL.
- Checkpointing transfers committed changes from the WAL into the main database.
- Readers and writers can operate concurrently in WAL mode.
- All processes using a WAL database must be on the same host.

## How It Works
1. Original database content remains in the main database file.
2. Changes are appended to the WAL file.
3. A commit record indicates that a transaction has committed.
4. Checkpointing transfers changes into the main database.

WAL can be enabled using:

    PRAGMA journal_mode=WAL;

## Relevance to This Project
The SRS requires SQLite WAL mode to improve concurrency between database readers and writers.

## Related SRS Requirements
- FR-3: SQLite WAL mode and concurrency safety.

## Related Notes
- [[SQLite-Transactions]]
- [[SQLite-Begin-Immediate-and-Locking]]

## Sources
- SQLite Documentation - Write-Ahead Logging
  https://www.sqlite.org/wal.html
