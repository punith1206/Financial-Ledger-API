
# SHA-256 Hashing

## Overview
SHA-256 is a cryptographic hash function that produces a fixed-length 256-bit hash from input data.

## Important Concepts
- SHA-256 produces a 256-bit digest.
- The same input produces the same digest.
- A small change in input produces a different digest with high probability.
- Hash functions are one-way functions.
- Hashes can be used to detect changes in stored data.

## How It Works
1. Provide input data to the SHA-256 algorithm.
2. The algorithm processes the input.
3. It produces a 256-bit digest.
4. The digest can be stored and later recomputed for verification.

Python provides SHA-256 through the hashlib module:

    import hashlib

    digest = hashlib.sha256(b"example").hexdigest()

## Relevance to This Project
The project uses SHA-256 for two purposes:
- Generating request fingerprints for idempotency.
- Maintaining a hash chain across ledger entries.

Each ledger entry hash depends on the previous hash and the current entry data.

## Related SRS Requirements
- FR-2: Request fingerprint.
- FR-4: Ledger hash chain.
- FR-5: Hash-chain verification.

## Related Notes
- [[HTTP-Idempotency]]
- [[Ledger-Design]]
- [[Ledger-Reconciliation]]

## Sources
- NIST FIPS PUB 180-4 - Secure Hash Standard
  https://csrc.nist.gov/pubs/fips/180-4/upd1/final
- Python Documentation - hashlib
  https://docs.python.org/3/library/hashlib.html
