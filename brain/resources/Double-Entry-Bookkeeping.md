
# Double-Entry Bookkeeping

## Overview
Double-entry bookkeeping is an accounting system in which every financial transaction affects at least two accounts.

## Important Concepts
- Every transaction has debit and credit entries.
- Total debits must equal total credits for each transaction.
- Accounts maintain records of increases and decreases.
- A general ledger contains the records of accounts and their balances.

## How It Works
For every financial transaction:
1. Record a debit entry.
2. Record a corresponding credit entry.
3. Ensure that total debits equal total credits.

Example:

A transfer of ₹500 from Wallet A to Wallet B:

- Debit Wallet A: ₹500
- Credit Wallet B: ₹500

Total debits = Total credits = ₹500.

## Relevance to This Project
The wallet API uses double-entry bookkeeping. Every successful transfer must create balanced debit and credit ledger entries.

## Related SRS Requirements
- FR-1: Opening balance entries.
- FR-2: Transfer ledger entries.
- FR-5: Reconciliation.

## Related Notes
- [[Ledger-Design]]
- [[Ledger-Reconciliation]]

## Sources
- OpenStax - Principles of Accounting, Section 3.1
  https://openstax.org/books/principles-financial-accounting/pages/3-1-describe-principles-assumptions-and-concepts-of-accounting-and-their-relationship-to-financial-statements
