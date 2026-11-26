# Traceability Matrix – Financial Ledger & Digital Wallet API

This matrix connects the project requirements with their related issues, pull requests, tests, skills and brain notes.

## 1. Functional Requirements

| Requirement | GitHub Issue | PR | Tests | Skill | Brain Notes |
|---|---|---|---|---|---|
| FR-1: Wallet Initialization | TBD – implementation issue | Pending | TQ-1, TQ-3, TQ-4 | SK-1 | [[Double-Entry-Bookkeeping]], [[Ledger-Design]] |
| FR-2: Idempotent Transfers | TBD – implementation issue | Pending | TQ-1, TQ-2, TQ-3, TQ-4 | SK-1 | [[HTTP-Idempotency]], [[Double-Entry-Bookkeeping]] |
| FR-3: Concurrency | TBD – implementation issue | Pending | TQ-2, TQ-3, TQ-4 | SK-1 | [[SQLite-Begin-Immediate-and-Locking]], [[SQLite-WAL-Mode]], [[Database-Concurrency-and-Race-Conditions]] |
| FR-4: Immutable Audit Trail and Reversals | TBD – implementation issue | Pending | TQ-2, TQ-3, TQ-4, TQ-9 | SK-1 | [[Ledger-Design]], [[SHA-256-Hashing]], [[SQLite-Triggers-and-Append-Only-Data]] |
| FR-5: Ledger Reconciliation | TBD – implementation issue | Pending | TQ-1, TQ-3, TQ-9 | SK-1 | [[Ledger-Reconciliation]], [[SHA-256-Hashing]] |

## 2. Engineering and Skill Requirements

| Requirement | GitHub Issue | PR | Verification | Skill / Brain Reference |
|---|---|---|---|---|
| SE-2: Architecture and Design | #7, #8, #9 | #10, #11, #12 | Completed - reviewed | Architecture and design documents |
| SE-3: Architecture Decision Records | #7 | #10 | Completed - reviewed | Relevant brain notes |
| SE-4: Development Plan | #7 | #10 | Completed - reviewed | Development plan |
| SE-5: Traceability Matrix | #7 | #10 | Completed - reviewed | This document |
| SE-6: Provider Interfaces | #7 | #10 | Completed - reviewed | System architecture |
| SK-2: local-check | #9 | #12 | Completed - evaluated | [[SQLite-Transactions]] |
| SK-3: brain-ingest | Existing Stage 1 work | Existing Stage 1 PR | Completed - evaluated | [[Double-Entry-Bookkeeping]] |
| SK-4: brain-refine | #8 | #11 | Completed - evaluated; PR step included in final cleanup | [[Ledger-Design]] |
| SK-5: brain-query | #9 | #12 | Completed - evaluated | [[Ledger-Reconciliation]] |

## 3. Pending Updates


- Add implementation issues and pull requests when implementation work begins.
- Update test and skill references as implementation progresses.
- Record skill evaluation results before each stage submission.
