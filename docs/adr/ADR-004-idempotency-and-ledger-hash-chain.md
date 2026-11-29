# ADR-004: Idempotency Fingerprints and Ledger Hash Chain Decision

## Status
Accepted

## Date
29 November 2026

## Context

Two risks need an answer in the design:

1. **Duplicate charges from retries.** If a client sends a transfer and the response is lost, it cannot tell whether the money moved. Retrying must be safe.
2. **Silent changes to the ledger.** Database triggers block normal edits and deletes, but someone with direct access to the database file could still alter a row. The project statement asks for a "tamper-evident" ledger, so any change must be detectable.

The SRS specifies the behaviour: an `Idempotency-Key` header with a SHA-256 fingerprint of the request (FR-2.1 to FR-2.5), and a SHA-256 hash chain over all ledger entries (FR-4.7, FR-4.8), verified by reconciliation (FR-5.4).

This ADR records the reasoning. It was implemented in the domain and transfer work (PR #33, PR #34 and PR #35).

## Decision

### Idempotency
1. Every transfer and reversal requires an `Idempotency-Key` header (1 to 64 letters, digits, hyphens or underscores).
2. The system computes a **request fingerprint**: the SHA-256 of the HTTP method, the path and the canonical request body (`compute_request_hash` in `app/domain/ledger.py`). The body is serialised with sorted keys and no extra whitespace, so field order does not change the fingerprint.
3. The key, fingerprint, response status and response body are stored in the `idempotency_keys` table in the **same write transaction** as the ledger entries and balance updates.
4. On a repeated key:
   - **Same fingerprint:** the stored response is returned with `Idempotent-Replayed: true` and nothing new is written.
   - **Different fingerprint:** the API returns `422 IDEMPOTENCY_KEY_REUSED` and changes nothing.
5. Because the method and path are part of the fingerprint, the same key used on a different endpoint counts as a different request.
6. A failed request (for example insufficient funds) stores no key, so the client can retry after correcting the problem.
7. Stored keys are kept without expiry, which satisfies the SRS minimum of 24 hours (TBD-03).

### Ledger hash chain
1. Every ledger entry stores `prev_hash` and `entry_hash`.
2. `entry_hash` is the SHA-256 of `prev_hash` together with the entry's transaction id, wallet id, direction, amount, currency and timestamp (`compute_entry_hash`).
3. `prev_hash` is the `entry_hash` of the entry with the previous sequence number; the first entry uses a fixed 64-zero constant (`GENESIS_PREV_HASH`).
4. There is **one chain for the whole ledger**.
5. Hashes are computed and written inside the same write transaction as the balance update ([ADR-003](ADR-003-concurrency-control.md)). Writers are serialised, so the chain cannot fork or contain gaps.
6. Reconciliation recomputes the chain from the first entry, and reports the first sequence number where the hash or sequence breaks (including sequence gaps, see defect D-001).

## Alternatives Considered

### Option 1: Request fingerprint plus stored response
- Detects a reused key with a different request and replays the original response exactly.
- Needs one extra table and a stored response.

### Option 2: Store only the key
- Simpler, but cannot tell a true retry from a different request that reuses the key, so a wrong request could be silently ignored.

### Option 3: Rely on client-generated transaction ids with no replay
- Prevents duplicates but returns an error on retry instead of the original result, which is a worse experience after a lost response.

### Option 4: Hash chain over the whole ledger
- Any change to an earlier entry breaks every later hash, and the first mismatch identifies where the tampering starts.
- Cheap to compute and verify with Python's `hashlib`.

### Option 5: Per-wallet hash chains
- Smaller chains, but a gap or reordering across wallets would not be noticed, and the chain would not cover the whole ledger.

### Option 6: Digital signatures or an external audit service
- Stronger guarantees against deliberate tampering, but requires key management or extra infrastructure that is out of scope.

## Reason for Selection

The fingerprint approach gives retries a safe, predictable result while still catching misuse of a key. The single hash chain gives a simple, verifiable record of the whole ledger using only the standard library. Both rely on the single write transaction from ADR-003, which is what keeps the stored key, entries, balances and hashes consistent with each other.

## Consequences

### Positive Consequences
- A retried transfer never charges twice, and the client receives the original response.
- Reusing a key for a different request is rejected rather than ignored.
- Changing, inserting, deleting or reordering ledger entries is detectable, and reconciliation names the first broken entry.
- No external services are needed.

### Negative Consequences
- The chain is tamper-**evident**, not tamper-**proof**. Someone with write access to the database who recomputes every later hash could produce a valid-looking chain. Stronger protection would need signatures or an external store of the latest hash.
- One global chain means entries must be written one at a time. This is already the case because of the serialised writers in ADR-003.
- The `idempotency_keys` table grows over time because keys are not expired.

## Verification

- `tests/test_ledger_hashing.py`: hashes link sequentially, tampering is detected, and the request fingerprint is canonical and depends on the endpoint.
- `tests/test_idempotency_repository.py`: stored records, duplicate keys, and rollback together with the surrounding transaction.
- `tests/test_transfer_service.py` and `tests/test_transfers_api.py`: replay returns the same response with `Idempotent-Replayed: true`, a changed body returns 422, and insufficient funds stores no key.
- `tests/test_transfer_concurrency.py`: concurrent requests with the same key create exactly one transfer.
- `tests/test_reconciliation_domain.py` and `tests/test_e2e_flow.py`: tampered entries, broken links and sequence gaps are reported; reconciliation names the first broken entry (TQ-9).

## References

- [[HTTP-Idempotency]]
- [[SHA-256-Hashing]]
- [[Ledger-Design]]
- [[Ledger-Reconciliation]]
- [[SQLite-Triggers-and-Append-Only-Data]]

## Related Requirements

- FR-2: Idempotent Transfers (FR-2.1 to FR-2.5, FR-2.8, FR-2.9)
- FR-3: Concurrency (FR-3.5)
- FR-4: Immutable Audit Trail (FR-4.7, FR-4.8)
- FR-5: Ledger Reconciliation (FR-5.4)
- NFR-2: Money moves only through balanced transactions