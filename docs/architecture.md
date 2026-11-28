# Architecture

![Architecture](architecture.svg)

![Architecture (PNG)](architecture.png)

The PDF asks for `docs/architecture.png`. The SVG is the editable source; the PNG (2000x800) is rendered from it by `scripts/make_architecture_png.py` (Pillow, a development-time tool only, not a runtime dependency). Edit the SVG, then re-run the script.

## Flow

```mermaid
flowchart LR
    A[Evidence file] --> B[register: hash + copy + read-only]
    B --> C[(SQLite: evidence, custody_event)]
    C --> D[manifest: canonical JSON + Ed25519]
    D --> E[manifests/CASE.manifest.json]
    E --> F[verify]
    A2[evidence_original_readonly/] --> F
    F --> G[MATCH / MISMATCH / NOT FOUND]
    F --> C
    G --> H[export CSV / JSON / PDF]
    D --> T[optional RFC 3161 .tsr]
    C --> M[Merkle root in manifest]
    U[CLI b1 / Flask API / Streamlit UI] -.RBAC + token.-> B
    U -.calls.-> D
    U -.calls.-> F
```

## Components (all under `src/b1evidence/`)

| Module | Responsibility |
|---|---|
| `config.py` | Paths for the runtime layout, ID and timezone validation, 1 MiB chunk constant, `B1Error`. |
| `ingest/hashing.py` | `stream_hash(path)` returns `(size, sha256, sha512)` in one binary pass. |
| `ingest/models.py` | `Evidence` dataclass with the 13 case-model fields. |
| `ingest/registry.py` | `register`, `list_evidence`, `make_working_copy`. Hashes the source, copies, re-hashes the copy, sets read-only, inserts the row and appends a `REGISTER` event. |
| `custody/db.py` | Schema and the two triggers that abort `UPDATE`/`DELETE` on `custody_event`. |
| `custody/ledger.py` | `append_event` (in a `BEGIN IMMEDIATE` transaction), `validate_chain`, `chain_state`. |
| `manifest/canonical.py` | Canonical JSON bytes: sorted keys, compact separators, UTF-8. |
| `manifest/keys.py` | Ed25519 key generation and loading, `key_id`. |
| `manifest/signing.py` | Build, sign and verify the manifest envelope. |
| `manifest/service.py` | `create_manifest`: build, sign, write to `manifests/`, append `SIGN_MANIFEST`; with a timestamper also writes `.tsr` and appends `TIMESTAMP`. |
| `manifest/timestamp.py` | RFC 3161 request building (hand-made DER), `Rfc3161Provider` (urllib), mock provider for tests, `verify_timestamp`. |
| `custody/merkle.py` | RFC 6962 style Merkle root and inclusion proofs over event hashes. |
| `rbac.py` | Opt-in roles and permissions from `users.json`; API token hashes. |
| `ops/backup.py`, `ops/audit.py` | `backup`/`restore` and the scheduled audit. |
| `verify/verifier.py` | `verify_case`: signature, per-file classification, chain check, `VERIFY` events. |
| `tamper/scenarios.py` | Five tamper functions, allowed only inside a disposable copy marked by `.b1_disposable`. |
| `report/exporters.py`, `report/pdf.py` | CSV, JSON and PDF reports; detached `.sig` signing and checking. |
| `cli.py`, `api/app.py`, `ui/app.py` | The three interfaces (CLI, Flask API, optional Streamlit UI); all call the same functions. |

## Registration sequence

1. Validate IDs, timezone, examiner and that the source is a regular file.
2. Hash the source (SHA-256, SHA-512, size).
3. Copy to `evidence_original_readonly/<evidence_id>__<name>`; hash the copy; abort and delete the copy if any value differs.
4. Set the read-only attribute (`os.chmod(path, S_IREAD)`).
5. Insert the `evidence` row (parameterised SQL) and append a `REGISTER` custody event.

## Verification sequence

1. Load the manifest envelope and the public key (`keys/<key_id>.pub.pem`, or `--public-key`).
2. Verify the Ed25519 signature over the canonical manifest.
3. For each manifest entry, take the expected size and hashes **from the manifest, not the database**, and hash the file in `evidence_original_readonly/`.
4. Classify: `MATCH/UNCHANGED`; `MISMATCH/MODIFIED`; `MISMATCH/TRUNCATED` (smaller size); `NOT FOUND/RENAMED` (stored name absent but another file in the directory has the recorded SHA-256, new name reported); `NOT FOUND/MISSING`.
5. Validate the custody chain, including that it still contains the chain head recorded in the manifest, and (when the manifest has `merkle_root`) that the Merkle root over the first `merkle_leaf_count` events matches.
6. Append one `VERIFY` event per file. No file is changed or repaired.

## Access and operations layer (0.2.0)

- **Authentication (API only):** `before_request` checks `Authorization: Bearer` against `B1_API_TOKEN` or the SHA-256 hashes in `users.json`; default deny when enabled.
- **Authorisation:** `rbac.require(root, actor, permission)` is called by each CLI command and API route. No `users.json` means no restriction.
- **Integrity extensions:** Merkle root and size are inside the signed manifest, so the existing Ed25519 signature covers them. Old manifests without those keys still verify (the Merkle check is skipped). An optional `.tsr` timestamp token sits beside the manifest and is not part of the signature.
- **Operations:** `backup` copies the database via the SQLite online backup API plus manifests and public keys; `audit` loops `verify_case` over manifests and writes a JSON report.
