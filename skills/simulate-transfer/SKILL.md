---
name: simulate-transfer
description: Exercise wallet funding, idempotent transfers, concurrent spending, and ledger reconciliation using isolated local test data.
---

# Simulate Transfer

## Purpose

Run the SRS SK-1 product workflow and report whether transfers preserve wallet balances and ledger consistency.

## Safety

- Use only a local API bound to `127.0.0.1` and a fresh, isolated SQLite database file for this run.
- Set `DATABASE_PATH` to that temporary database and configure a throwaway `ADMIN_TOKEN` for local testing. Never use the repository's default `ledger.db`, existing user data, or a shared or production service.
- Use unique test emails and idempotency keys. Never print or include the admin token in the report.
- If the base URL is not local or the database is not isolated, stop and report BLOCKED. Do not send write requests.

## Instructions

1. Read `AGENTS.md`, the SRS requirements for FR-1 through FR-5 and SK-1, and the relevant Brain notes.
2. From the repository root, start `uvicorn app.main:app --host 127.0.0.1 --port 8000` using the active project environment. Set `DATABASE_PATH` to the isolated database file and `ADMIN_TOKEN` to a throwaway local-test value for that process.
3. Call `GET /health` and confirm the API responds successfully before continuing.
4. Create two users with unique test emails. Create an INR wallet for each: give the source wallet an opening balance of `1000` minor units and the destination wallet `0`. Record both wallet IDs and their initial balances.
5. Transfer `100` minor units from the source to the destination with an `Idempotency-Key`. Repeat the exact same request with the same key. Confirm both responses are `201`, the replay has `Idempotent-Replayed: true`, the response bodies match, and balances and wallet ledger-entry counts did not change on replay.
6. Submit two genuinely concurrent transfers of `600` minor units from the same source wallet to the destination, each with a distinct `Idempotency-Key`. Confirm exactly one succeeds with `201` and the other returns `422` with `INSUFFICIENT_FUNDS`. If either returns `503`, record it and retry that exact request with the same key and body after the indicated `Retry-After`; do not change its payload or key. Report the concurrency check as not passed if the final results are not one success and one insufficient-funds response.
7. Fetch both wallet balances. For the stated amounts, expect a source balance of `300` and destination balance of `700`.
8. Call `GET /v1/admin/reconciliation` with the throwaway token in `X-Admin-Token`. Confirm the response is `PASS` with an empty `problems` list. Record the reported wallet and ledger-entry counts.
9. Report each step as PASS, FAIL, or BLOCKED. Include the HTTP outcomes, initial and final balances, replay result, concurrency result, and reconciliation counts. Do not claim overall success if a required check failed or was blocked.
10. Stop the local server and remove only the temporary database and other temporary files created for this run. Never delete or modify `ledger.db` or unrelated files.

## Output

A concise checklist for API health, wallet creation and starting balances, transfer and replay, concurrent transfers, final balances, reconciliation, and overall result. Include the reason for every FAIL or BLOCKED result.

## References

- [[HTTP-Idempotency]]
- [[Database-Concurrency-and-Race-Conditions]]
- [[Ledger-Reconciliation]]

## Related SRS Requirements

- FR-1: Wallet initialization
- FR-2: Idempotent transfers
- FR-3: Concurrent balance mutability
- FR-5: Ledger reconciliation
- SK-1: simulate-transfer
