
# Ledger Design

## Overview
A financial ledger is a record of financial transactions and their effects on accounts. A well-designed ledger maintains a reliable history of all financial operations.

## Important Concepts
- Ledger transactions group related financial entries.
- Each ledger entry belongs to a transaction and an account or wallet.
- Debit and credit entries record the movement of money.
- Transaction records should be immutable.
- Balances can be calculated from the ledger entries.

## How It Works
1. A financial operation creates a ledger transaction.
2. The transaction contains corresponding debit and credit entries.
3. Each entry records its wallet, direction, amount, currency and timestamp.
4. The ledger provides the history used to calculate balances.

## Relevance to This Project
The project uses ledger_transactions and ledger_entries tables. Wallet transfers must create balanced entries, and existing ledger records must not be modified or deleted.

## Related SRS Requirements
- FR-1: Opening balance transactions.
- FR-2: Transfer entries.
- FR-4: Immutable audit trail.

## Related Notes
- [[Double-Entry-Bookkeeping]]
- [[SQLite-Triggers-and-Append-Only-Data]]
- [[Ledger-Reconciliation]]

## Sources
- OpenStax - Principles of Financial Accounting
  https://openstax.org/books/principles-financial-accounting/pages/3-1-describe-principles-assumptions-and-concepts-of-accounting-and-their-relationship-to-financial-statements
