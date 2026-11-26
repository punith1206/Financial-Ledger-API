# SQLite Read Transactions and Snapshot Consistency

## Overview
A SQLite read transaction gives a connection a consistent view of the database for the duration of that transaction. In WAL mode, this is snapshot isolation: the reader sees the committed database state that existed when its read snapshot began, even if other connections commit changes while the reader remains active. This is useful when several related queries must describe one coherent database state.

## Important Concepts
- **Read transaction:** A transaction used to read data. SQLite permits multiple simultaneous read transactions on separate connections, while allowing only one simultaneous write transaction.
- **Snapshot:** The historical database state visible to a read transaction. Later commits from other connections are not visible until the read transaction ends and a new one begins.
- **WAL end mark:** In WAL mode, a reader records the last valid commit position when its read transaction starts. It uses that same position for the duration of the transaction.
- **WAL concurrency:** Readers can continue reading their snapshots while a writer appends committed changes to the WAL.
- **Transaction lifetime:** The snapshot remains stable until the transaction ends with `COMMIT` or `ROLLBACK`. A long-running reader can delay a checkpoint from completing.
- **`SQLITE_BUSY_SNAPSHOT`:** In WAL mode, this can occur if a connection tries to upgrade an old read transaction to a write transaction after another connection has committed changes. A read-only reconciliation should not attempt such an upgrade.

## How It Works
1. Open a database connection and explicitly begin a read transaction (for example, `BEGIN`; SQLite's default transaction mode is deferred).
2. Execute the related `SELECT` statements. The first read establishes the snapshot used by the transaction.
3. In WAL mode, SQLite records the WAL end mark for this reader. Each query in the transaction reads from the same snapshot, ignoring commits appended after that end mark.
4. Other connections may commit writes while the reader is active. Those writes do not change what the reader sees.
5. Finish all reads and end the transaction with `COMMIT` (or `ROLLBACK` if the operation is being abandoned). A later transaction can then see newer commits.

For a consistent multi-query report, all queries must run on the same connection and inside the same explicit read transaction. Running each query as a separate autocommit operation can allow a commit to occur between queries, so the results may describe different database states.

## Relevance to Financial Ledger & Digital Wallet API
The reconciliation endpoint must compare ledger-derived values with stored wallet balances and verify debit/credit totals and the hash chain. If those checks run as separate transactions, a transfer could commit between queries. For example, a query might read a wallet balance before a transfer while a later query reads ledger entries after that transfer; the comparison could report a mismatch even though the committed database is correct.

FR-5.6 specifically requires reconciliation to be read-only and to run in one read transaction so concurrent transfers cause no false alarms. A single read snapshot makes the wallet, ledger, totals and hash-chain queries observe one committed state. In WAL mode, a concurrent transfer can commit while reconciliation continues reading its earlier snapshot; reconciliation does not see a mixture of pre-transfer and post-transfer values.

This is distinct from the write path: FR-3.1 requires data-changing requests to use `BEGIN IMMEDIATE`. Reconciliation is read-only, so it should use a read transaction rather than acquiring a write transaction with `BEGIN IMMEDIATE`. Keep the read transaction limited to the reconciliation work because long-lived readers can hold back WAL checkpoint progress.

## Related SRS Requirements
- **FR-5.1:** The reconciliation endpoint is an admin-token-protected GET endpoint.
- **FR-5.2:** Reconciliation verifies that total debits equal total credits overall and for every transaction.
- **FR-5.3:** Reconciliation verifies each stored wallet balance against credits minus debits.
- **FR-5.4:** Reconciliation recomputes the hash chain and identifies the first incorrect entry.
- **FR-5.5:** The response reports PASS or FAIL, counts and detected problems.
- **FR-5.6:** The check is read-only and runs in one read transaction so concurrent transfers cause no false alarms.
- **FR-3.1–FR-3.3:** Data-changing requests use `BEGIN IMMEDIATE`, WAL mode and the specified busy timeout. These write-path requirements are complementary to, not a replacement for, FR-5.6's read transaction.
- **TQ-3:** End-to-end tests cover FR-1 to FR-5.
- **TQ-4:** Negative and simultaneous-transfer tests demonstrate race safety.
- **TQ-9:** A tamper test verifies that reconciliation detects a broken hash chain.

## Related Notes
- [[SQLite-Transactions]]
- [[SQLite-WAL-Mode]]
- [[SQLite-Begin-Immediate-and-Locking]]
- [[Database-Concurrency-and-Race-Conditions]]
- [[Ledger-Reconciliation]]

## Sources
- SQLite Documentation — Transaction Control: https://www.sqlite.org/lang_transaction.html
- SQLite Documentation — Isolation In SQLite: https://www.sqlite.org/isolation.html
- SQLite Documentation — Write-Ahead Logging: https://www.sqlite.org/wal.html
- SQLite Documentation — Result and Error Codes (`SQLITE_BUSY_SNAPSHOT`): https://www.sqlite.org/rescode.html
