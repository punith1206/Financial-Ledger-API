
# Ledger Reconciliation

## Overview
Ledger reconciliation is the process of checking whether financial records are consistent and correctly balanced.

## Important Concepts
- Total debits must equal total credits.
- Each individual transaction must balance.
- Wallet balances must agree with their ledger entries.
- Stored hashes must match hashes recomputed from ledger data.
- Reconciliation should identify inconsistencies.

## How It Works
1. Calculate the total debit amount.
2. Calculate the total credit amount.
3. Compare debit and credit totals.
4. Verify that each transaction balances.
5. Recalculate wallet balances using ledger entries.
6. Recompute the ledger hash chain.
7. Report any inconsistencies found.

## Relevance to This Project
The reconciliation endpoint checks accounting correctness, wallet balances and ledger integrity. It is an administrative, read-only operation.

## Related SRS Requirements
- FR-5: Ledger reconciliation.
- FR-4: Hash-chain integrity.

## Related Notes
- [[Double-Entry-Bookkeeping]]
- [[Ledger-Design]]
- [[SHA-256-Hashing]]

## Sources
- OpenStax - Principles of Financial Accounting
  https://openstax.org/books/principles-financial-accounting/pages/3-1-describe-principles-assumptions-and-concepts-of-accounting-and-their-relationship-to-financial-statements
