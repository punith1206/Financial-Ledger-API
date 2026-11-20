# Double-Entry Bookkeeping

## Overview
Double-entry bookkeeping is an accounting system in which every financial transaction affects at least two accounts. One side of the transaction is recorded as a debit and the other as a credit, and the two sides always add up to the same amount. This keeps the books internally consistent and makes errors easy to detect.

## Important Concepts
These concepts come from the OpenStax source (section 3.1):

- **Account:** a record of the increases and decreases of one item, such as one asset or one liability.
- **General ledger:** the complete collection of a business's accounts and their balances.
- **Double-entry rule:** each transaction changes at least two accounts, with at least one debit and at least one credit.
- **Balanced transaction:** total debits equal total credits for every transaction.
- **Debit and credit:** a debit is an entry on the left side of an account and a credit is an entry on the right side. They are not "good" or "bad" and do not mean "increase" or "decrease" by themselves.
- **Effect depends on account type:** assets, expenses and dividends increase with a debit. Liabilities, equity and revenue increase with a credit.
- **Ending balance:** the difference between an account's total debits and total credits.

## How It Works
For every financial transaction:
1. Identify the accounts affected (at least two).
2. Record at least one debit entry and at least one credit entry.
3. Check that total debits equal total credits.

Example:

A transfer of ₹500 from Wallet A to Wallet B (stored in the API as 50,000 paise):

| Ledger entry | Wallet | Amount | Effect on balance |
|---|---|---|---|
| Debit | Wallet A | ₹500 | decreases (e.g. ₹1,000 to ₹500) |
| Credit | Wallet B | ₹500 | increases (e.g. ₹0 to ₹500) |

Total debits = Total credits = ₹500.

## Relevance to This Project
The wallet API uses double-entry bookkeeping. Every successful transfer must create balanced debit and credit ledger entries.

This part is the project's own convention (from the SRS), not from OpenStax:
- A wallet balance equals its total credits minus its total debits (BR-2). A credit increases a wallet and a debit decreases it, so a wallet behaves like a liability account (the system owes the user that money).
- A non-zero opening balance is recorded as a credit on the new wallet and a debit on the system wallet of that currency (FR-1.4). Only the system wallet may go negative.
- Because every transaction balances, the wallet balances of one currency always add up to zero (BR-3).
- The debit and credit of a transfer are written together in one database transaction (FR-2.8).

## Related SRS Requirements
- FR-1 (FR-1.4): Opening balance entries.
- FR-2 (FR-2.8): Transfer ledger entries.
- FR-5 (FR-5.2, FR-5.3): Reconciliation checks that debits equal credits and that wallet balances match the ledger.
- BR-1: In every ledger transaction, total debits equal total credits.
- BR-2: A wallet's balance equals its credits minus its debits.
- BR-3: For each currency, all wallet balances, including the system wallet, add up to zero.

## Related Notes
- [[Ledger-Design]]
- [[Ledger-Reconciliation]]
- [[SQLite-Transactions]]

## Sources
- OpenStax, *Principles of Accounting, Volume 1: Financial Accounting*, Section 3.1, "Describe Principles, Assumptions, and Concepts of Accounting and Their Relationship to Financial Statements" (see the subsections "Double-Entry Bookkeeping", "Debits and Credits" and "Normal Balance of an Account"). Authors: Franklin, Graybeal, Cooper.
  https://openstax.org/books/principles-financial-accounting/pages/3-1-describe-principles-assumptions-and-concepts-of-accounting-and-their-relationship-to-financial-statements
- Project SRS v1.0 for BR-1 to BR-3 and the FR requirements above. OpenStax covers general accounting only. Wallet-specific rules come from the SRS.
