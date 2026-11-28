# Design decisions and assumptions

The PDF leaves several points open. These are the choices made, each of which can be revisited.

| Open point | Decision | Reason |
|---|---|---|
| CLI framework | `argparse` (stdlib), console script `b1`, also `python -m b1evidence` | No extra dependency; few subcommands. |
| API | Flask, synchronous, app factory `create_app(root)` | Thin local layer, testable with Flask's test client. FastAPI would add an ASGI server for auto-generated docs that are not needed; the API is documented by hand. |
| PDF library | `reportlab` | Pure pip install, no system binaries on Windows. |
| Streamlit | Optional extra `.[ui]`, `src/b1evidence/ui/app.py`, launched by `b1 ui` or `streamlit run` | Added after the first build on request. Lives inside the package so `b1 ui` can find it after install; thin layer over the same service functions; bound to 127.0.0.1. |
| Read-only originals on Windows | `os.chmod(path, stat.S_IREAD)`, equal to `attrib +R`; `icacls` deny ACL documented as optional hardening | One call works on Windows and POSIX; clearly a safeguard, not a security boundary. |
| Key management | `b1 keygen` at runtime into `<root>/keys/`; optional passphrase via `B1_KEY_PASSPHRASE`; backup is documentation, rotation is `b1 rotate-key` (0.2.0) | PDF step 5 asks for documentation; the command is an extension. |
| Key id | First 16 hex chars of SHA-256 of the raw 32-byte public key | Short, stable, derivable from the public key. |
| Hash chain | One global chain; first `previous_event_hash` is 64 zeros; `event_hash` = SHA-256 of canonical JSON of the seven other fields | Simple and verifiable. |
| Manifest chain binding | Manifest stores `chain_head` and `event_count`; verification checks the chain still contains that head | Detects tail truncation up to the last signed manifest. |
| Verify result | Status is exactly `MATCH`, `MISMATCH` or `NOT FOUND`; a `detail` field refines it | PDF step 6 and 7. |
| Source of truth when verifying | The signed manifest, not the database | The database can be altered; the signature cannot be forged without the key. |
| NIST CFReDS | Not downloaded; marked placeholder in `data/README.md` | Dataset selection and licence review need the user; no network assumption. |
| `B1.pdf` | Not committed (git-ignored) | It is an excerpt of a copyrighted handbook with no stated redistribution right. |
| Licence | MIT, copyright holder `kumarc101203` | A public repo without a licence is all-rights-reserved; the user chose none, so MIT is assumed. Change it if you prefer. |
| Second capture (experiment matrix) | A second corpus generated with another seed, no tuning | Stands in for held-out data. |
| Demo video, GitHub release | Not produced | Out of scope for an agent; listed as user to-dos in the README. |

## Repository layout adaptation (PDF section D)

| PDF folder | B1 folder | Why |
|---|---|---|
| `src/ingest` | `src/b1evidence/ingest` | Hashing, case model, registration. |
| `src/normalize` | `src/b1evidence/custody` | Metadata is normalised into the ledger and chain. |
| `src/detect_or_analyze` | `src/b1evidence/verify` | The "analysis" is tamper detection. |
| `src/report` | `src/b1evidence/report` | CSV, JSON, PDF. |
| (none) | `manifest`, `tamper`, `api` | Signing, tamper scenarios, HTTP layer. |
| `docs/architecture.png` | `docs/architecture.svg` and `docs/architecture.png` | SVG is the editable source, PNG is rendered from it (0.2.0). |
| `notebooks/` | `notebooks/README.md` only | No notebooks are used. |
| `requirements.txt` or `pyproject.toml` | `pyproject.toml` | Dependencies and the `b1` script. |
| `results/`, `configs/`, `tests/` | same | As specified. |

The package lives under `src/b1evidence/` (rather than loose folders in `src/`) so it is importable and installable with `pip install -e .`.

## Hashing and chain details

- Files are read in binary mode in 1 MiB chunks; SHA-256 and SHA-512 are computed in one pass.
- Canonical JSON is used for both manifest signatures and event hashes.
- All SQL uses bound parameters.

## Decisions for 0.2.0

| Open point | Decision | Reason |
|---|---|---|
| Version | **0.2.0**, not 1.0.0 | Required checklist items stay open (demo video, GitHub release until published, CFReDS); hardware keys and anchoring are out of scope. 1.0.0 would overclaim. |
| RBAC | Opt-in. Roles `examiner`, `reviewer`, `admin` in `<root>/users.json` (name to role, optional `token_sha256`). File absent means RBAC off. First user must be an admin. One function `rbac.require(root, actor, permission)` is called by each CLI command and API route | Smallest design that keeps 0.1.0 behaviour. On the CLI the actor is declared text, so this is authorisation of a name, not authentication. |
| Permission map | examiner: register, copy, manifest, verify, export, tamper-demo, hash, list, chain-check (plus read-only verify-timestamp, verify-report, merkle-proof). reviewer: list, verify, export, chain-check, merkle-proof, audit (plus verify-timestamp, verify-report); no register or manifest. admin: everything | A reviewer cannot change evidence or sign. |
| API auth | `B1_API_TOKEN` enables it; `Authorization: Bearer`; `hmac.compare_digest`; every route (including unknown paths) returns 401 when enabled and the token is missing or wrong. Tokens in `users.json` map to a user and role; otherwise actor `api`, role from `B1_API_ROLE` (default `examiner`) | Default deny when enabled, compatible when off. |
| Merkle | RFC 6962 style tree (leaf SHA-256(0x00 + event hash), node SHA-256(0x01 + l + r)) over events 1..N. Manifest gains `merkle_root`, `merkle_leaf_count`; the verifier checks them only when present. Linear chain and `event_hash` unchanged | Backward compatible; the existing signature covers the manifest dict. |
| RFC 3161 | Off by default. Hand-built DER request, `urllib` POST, no new dependency. Token saved as `.tsr`. `verify-timestamp` checks status and digest only; full CMS and TSA-chain validation is delegated to `openssl ts -verify` | No heavy dependency, honest about what is checked. |
| Signed reports | Detached `.sig` JSON per exported file (`export --sign`), `verify-report`; API `sign=1` adds `report_signature` | Detached, as requested. |
| Backup and restore | SQLite online backup, manifests, public keys, `key_id.txt`, `backup_manifest.json` with SHA-256 per file. Never private keys, never originals. Restore only into a root without `custody.db` and checks the chain | Backups are the real protection against database loss; originals are large and need OS-level backup. |
| Key rotation | `rotate-key` moves the private key to `keys/retired/`, keeps old public keys, appends `KEY_ROTATE` | The verifier already loads `keys/<key_id>.pub.pem`; `load_private` globs only the top level. |
| Audit | `b1 audit` runs `verify_case` per manifest, writes `reports/audit_<utc>.json`, exit 1 on any failure; Task Scheduler and cron examples | Roadmap item for scheduled verification. |
| Large files | `b1 hash` streams in 1 MiB chunks with an optional progress callback. No E01/EWF parser | Hashing only, as requested. |
| Docker | Dockerfile (python:3.12-slim, non-root, `VOLUME /data`) and compose file written, not built | Docker was not installed; documented in [docker.md](docker.md). |
| CFReDS | Not used. The site answered but no readable dataset terms were found, so nothing was downloaded; reason recorded in `data/README.md` | No invented provenance. |
| Architecture PNG | Rendered from the SVG by `scripts/make_architecture_png.py` (Pillow, dev-only) | No browser or cairosvg available. |
| `b1 serve --host` | Non-loopback host requires `B1_API_TOKEN` | Prevents an accidental open API. |
