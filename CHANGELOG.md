# Changelog

## 0.1.0

- Initial full build of B1: streaming SHA-256/SHA-512 hashing, case model, read-only originals and working copies.
- Append-only, hash-chained `custody_event` table with SQLite triggers.
- Ed25519 signed canonical-JSON manifest; keys generated at runtime.
- Verification with MATCH / MISMATCH / NOT FOUND and rename detection.
- Tamper scenarios, CSV/JSON/PDF reports, CLI (`b1`), Flask API.
- Validation script, generated corpora, signed sample manifest, documentation set.
- Licence: MIT (assumed; the requester did not specify one).
