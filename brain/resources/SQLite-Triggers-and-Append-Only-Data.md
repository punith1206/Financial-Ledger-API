
# SQLite Triggers and Append-Only Data

## Overview
SQLite triggers are database operations that execute automatically when specified events occur on a table.

## Important Concepts
- Triggers can execute on INSERT, UPDATE and DELETE operations.
- Triggers can run BEFORE or AFTER an operation.
- RAISE() can be used inside a trigger to report a constraint error.
- Triggers can enforce database-level restrictions.

## How It Works
A trigger is attached to a database table and executes when its specified event occurs.

For example, a BEFORE UPDATE trigger can reject attempts to modify existing ledger entries.

A BEFORE DELETE trigger can similarly reject deletion attempts.

## Relevance to This Project
The SRS requires ledger entries and ledger transactions to be immutable. SQLite triggers will prevent UPDATE and DELETE operations on these tables.

## Related SRS Requirements
- FR-4: Immutable audit trail.
- TQ-9: Ledger tampering tests.

## Related Notes
- [[Ledger-Design]]
- [[Ledger-Reconciliation]]

## Sources
- SQLite Documentation - CREATE TRIGGER
  https://www.sqlite.org/lang_createtrigger.html
