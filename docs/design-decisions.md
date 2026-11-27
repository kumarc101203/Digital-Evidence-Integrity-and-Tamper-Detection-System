# Design decisions and assumptions

The PDF leaves several points open. These are the choices made, each of which can be revisited.

| Open point | Decision | Reason |
|---|---|---|
| CLI framework | `argparse` (stdlib), console script `b1`, also `python -m b1evidence` | No extra dependency; few subcommands. |
| API | Flask, synchronous, app factory `create_app(root)` | Thin local layer, testable with Flask's test client. FastAPI would add an ASGI server for auto-generated docs that are not needed; the API is documented by hand. |
| PDF library | `reportlab` | Pure pip install, no system binaries on Windows. |
| Streamlit | Optional extra `.[ui]`, `src/b1evidence/ui/app.py`, launched by `b1 ui` or `streamlit run` | Added after the first build on request. Lives inside the package so `b1 ui` can find it after install; thin layer over the same service functions; bound to 127.0.0.1. |
| Read-only originals on Windows | `os.chmod(path, stat.S_IREAD)`, equal to `attrib +R`; `icacls` deny ACL documented as optional hardening | One call works on Windows and POSIX; clearly a safeguard, not a security boundary. |
| Key management | `b1 keygen` at runtime into `<root>/keys/`; optional passphrase via `B1_KEY_PASSPHRASE`; backup and rotation are documentation only | Matches PDF step 5. |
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
| `docs/architecture.png` | `docs/architecture.svg` | Text-based and renders on GitHub. |
| `notebooks/` | `notebooks/README.md` only | No notebooks are used. |
| `requirements.txt` or `pyproject.toml` | `pyproject.toml` | Dependencies and the `b1` script. |
| `results/`, `configs/`, `tests/` | same | As specified. |

The package lives under `src/b1evidence/` (rather than loose folders in `src/`) so it is importable and installable with `pip install -e .`.

## Hashing and chain details

- Files are read in binary mode in 1 MiB chunks; SHA-256 and SHA-512 are computed in one pass.
- Canonical JSON is used for both manifest signatures and event hashes.
- All SQL uses bound parameters.
