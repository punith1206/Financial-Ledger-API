
# HTTP Idempotency

## Overview
Idempotency means that repeating the same request has the same intended effect as performing it once. It is important for APIs where clients may retry requests because of network failures.

## Important Concepts
- An idempotency key uniquely identifies a client operation.
- A request fingerprint identifies the contents of a request.
- Repeating a request with the same key and same contents should replay the original result.
- Reusing a key with different request contents should be rejected.
- Idempotency records must be stored persistently.

## How It Works
1. The client sends a request with an Idempotency-Key.
2. The server checks whether the key already exists.
3. If the key exists with the same request fingerprint, the original response is returned.
4. If the key exists with a different fingerprint, the request is rejected.
5. If the key is new, the operation is processed and its key and response are stored atomically.

## Relevance to This Project
The transfer API requires idempotency keys to prevent duplicate transfers when clients retry requests.

The project stores a SHA-256 request fingerprint and the original response.

## Related SRS Requirements
- FR-2: Idempotent transfers.
- FR-3: Concurrent requests using the same key.

## Related Notes
- [[Ledger-Design]]
- [[SQLite-Transactions]]
- [[Database-Concurrency-and-Race-Conditions]]

## Sources
- IETF RFC 9110 - HTTP Semantics
  https://www.rfc-editor.org/rfc/rfc9110
