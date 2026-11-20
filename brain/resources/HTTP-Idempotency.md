# HTTP Idempotency

## Overview
Networks fail. A client that sends a transfer and never receives the response cannot tell whether the transfer happened. It has to choose between retrying (risking a duplicate) and giving up (risking a lost operation). Idempotency is the property that makes retrying safe: repeating the same request has the same intended effect as performing it once.

This note separates two things:
- **General HTTP semantics** from RFC 9110, which define idempotent methods and the retry rules.
- **Project behaviour** from our SRS (SRS v1.0, `docs/SRS_Document.pdf`), which defines how our wallet API uses an `Idempotency-Key` header. RFC 9110 does not define this header or our storage and replay behaviour.

## General HTTP semantics (RFC 9110, Section 9.2.2)
- A method is idempotent if the intended effect on the server of several identical requests is the same as the effect of one request.
- PUT, DELETE and the safe methods (GET, HEAD, OPTIONS, TRACE) are idempotent. POST is not.
- The property covers only what the client requested. A server may still log every request or keep history.
- The purpose is safe automatic retry: if the connection fails before the response is read, a client may resend an idempotent request, knowing the intended effect is unchanged.
- A client should not automatically retry a non-idempotent request unless it knows the request is effectively idempotent or can detect that the original was never applied. A proxy must not automatically retry one.

A transfer is a POST, so HTTP gives no built-in guarantee that a retry is safe. The application has to provide it.

## Why retries can cause duplicate operations
1. The client sends a transfer.
2. The server applies it, but the response is lost (timeout, dropped connection).
3. The client cannot know the outcome and retries.
4. Without protection, the server treats the retry as a new transfer and charges twice.

This is the failure NFR-2 forbids: no retry, crash or concurrent request may cause a double charge.

## Idempotency key (project behaviour, SRS)
An idempotency key is a client-chosen value that identifies one logical operation. The SRS requires it as follows:
- FR-2.1: `POST /v1/transfers` and reversals require an `Idempotency-Key` header of 1 to 64 characters (letters, digits, hyphen, underscore). Otherwise the API returns 400.
- SRS section 2.7 (assumption): clients reuse the same key when retrying one operation and use a new key for a new operation. The server cannot enforce this, so it is an assumption.
- FR-2.9: stored keys are kept for at least 24 hours (TBD-03).

## Request fingerprint (project behaviour, SRS)
A request fingerprint identifies the contents of a request. Per FR-2.3 it is a SHA-256 hash of the HTTP method, the path and the canonical body. Because the method and path are included, the same key used on a different endpoint counts as a different request.

The key says "which operation". The fingerprint says "what was asked". Together they let the server tell a true retry from a mistake.

## How the wallet API handles each case
| Situation | Behaviour | SRS |
|---|---|---|
| New key, valid body | Transfer is made and 201 is returned. | 4.2.2 |
| Same key, same fingerprint | Stored response is returned, no new ledger entries, header `Idempotent-Replayed: true` added. | FR-2.4 |
| Same key, different fingerprint | 422 is returned, nothing changes. | FR-2.5 |
| Transfer exceeds source balance | 422 INSUFFICIENT_FUNDS, nothing written, no key stored. | FR-2.7 |
| Concurrent requests, same key | Exactly one transfer is created, the others receive the stored response. | FR-3.5 |

Example: a client sends 50000 minor units (INR 500) with key `tx-1001`, and the response is lost. Retrying `tx-1001` with the identical request returns the original response and moves no money. Sending `tx-1001` with amount 60000 returns 422, because the fingerprint differs.

## Storage and atomicity
FR-2.3 requires the key, fingerprint and response to be stored. The SRS data model lists table `idempotency_keys` with `key` (primary key), `request_hash`, `response_status`, `response_body` and `created_at`. FR-2.8 requires a successful transfer to write the debit entry, the credit entry, both balance updates and the idempotency key in one database transaction. Any failure rolls everything back. Storing the key outside the transaction could leave a key without a transfer, or a transfer without a key.

## RFC 9110 versus our SRS
| Topic | Source |
|---|---|
| Definition of idempotent methods, retry rules, POST not idempotent | RFC 9110 Section 9.2.2 |
| `Idempotency-Key` header, 1-64 characters | SRS FR-2.1 |
| SHA-256 fingerprint of method, path and canonical body | SRS FR-2.3 |
| Replay, `Idempotent-Replayed: true`, 422 on mismatch | SRS FR-2.4, FR-2.5 |
| One transaction for entries, balances and key | SRS FR-2.8 |
| 24-hour retention | SRS FR-2.9 (TBD-03) |

## Related SRS Requirements
- FR-2 (FR-2.1, FR-2.3, FR-2.4, FR-2.5, FR-2.7, FR-2.8, FR-2.9): Idempotent transfers.
- FR-3 (FR-3.5): Concurrent requests using the same key.
- NFR-2: No double charge from retry, crash or concurrency.
- TQ-1, TQ-4: Idempotency-key hashing tests and bad idempotency payload tests.

## Related Notes
- [[Ledger-Design]]
- [[SQLite-Transactions]]
- [[Database-Concurrency-and-Race-Conditions]]
- [[SHA-256-Hashing]]
- [[SQLite-Begin-Immediate-and-Locking]]

## Sources
- IETF RFC 9110, "HTTP Semantics", Section 9.2.2 (Idempotent Methods): https://www.rfc-editor.org/rfc/rfc9110
- Financial Ledger & Digital Wallet API, Software Requirements Specification v1.0 (`docs/SRS_Document.pdf`), Sections 2.7, 4.2, 4.3, 5.2 and the data model.
