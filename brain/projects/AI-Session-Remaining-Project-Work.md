# AI Session - Remaining Project Work After Code Freeze

## Goal
Identify remaining Stage 3 and Stage 4 work after implementation freeze without reopening completed code unnecessarily.

## Context
- Core implementation review is complete.
- Team reported passing tests and successful local checks.
- Remaining work is process evidence, documentation, reproducibility, demonstration and submission preparation.

## Recommended Remaining Work

### 1. Repository and CI Verification
- Ensure implementation is merged into the original repository.
- Run checks from a clean checkout.
- Verify CI covers tests, Ruff, compilation/documentation checks and secret scanning as applicable.
- Confirm no secrets or generated artifacts are committed.

### 2. Documentation and Traceability
- Verify README/setup instructions against final implementation.
- Align SRS, architecture/design and API docs with implementation.
- Create/update requirements-to-implementation-to-test traceability.
- Record genuine deviations or limitations.

### 3. AI-Assisted SDLC Artifacts
- Review `AGENTS.md` and project instructions.
- Validate relevant skills (including local-check and simulate-transfer workflows).
- Document Second Brain/knowledge-note usage and updating/querying.
- These artifacts can be completed after code commits; they need not be mixed into implementation commits.

### 4. Reproducible Demonstration
Using a fresh database:
- Start app and check health.
- Create users and wallets.
- Set up opening balances as supported.
- Transfer and verify balances.
- Retry with the same idempotency key to show no duplicate.
- Demonstrate reversal if in scope.
- Inspect ledger and run reconciliation.
- Show OpenAPI docs.

Automated E2E tests and a repeatable live/demo workflow are different forms of evidence.

### 5. Final Report and Submission
Use the institution's format, covering as applicable:
- Abstract, introduction, problem, objectives and scope.
- Requirements and analysis.
- Architecture/design, stack and database.
- Implementation and testing/results.
- AI-assisted SDLC/workflow.
- Team contributions.
- Limitations, future work, conclusion and references.

Prepare slides, evidence/screenshots and viva explanations if required.

## Suggested Order
1. Transfer implementation and complete PR reviews.
2. Verify merged code from a clean checkout.
3. Freeze code except genuine defects or requirement gaps.
4. Complete traceability and documentation alignment.
5. Finalize AI workflow/Second Brain artifacts.
6. Prepare repeatable demo.
7. Finish report, presentation and submission evidence.

## Related Notes
- [[Financial-Ledger-API]]
- [[Stage-3-Review]]
- [SRS v1.0](../../docs/SRS_Document.pdf)
- [Traceability matrix](../../docs/planning/traceability-matrix.md)
