# Changelog

## 0.2.0 - 2026-11-28

### Added
- Merkle root (RFC 6962 style) over custody events, signed in the manifest (`merkle_root`, `merkle_leaf_count`); verifier checks it when present; `b1 merkle-proof` prints an inclusion proof.
- Optional RFC 3161 timestamp token for a manifest: `b1 manifest --timestamp-url` (or `B1_TSA_URL`), `b1 verify-timestamp`. Tested against a mock TSA only.
- Signed reports: `b1 export --sign` writes a detached `.sig`; `b1 verify-report`; API `GET /export/<case>?sign=1`.
- Key rotation: `b1 rotate-key`, `b1 keys`; retired private keys move to `keys/retired/`, old public keys stay. New custody events `KEY_ROTATE` and `TIMESTAMP`.
- `b1 hash FILE [--expect-sha256] [--progress]` and `b1 verify --no-record`.
- Opt-in RBAC: roles examiner, reviewer, admin in `<root>/users.json`, `b1 user add|list|remove`, enforced on every CLI command and API route.
- API bearer-token authentication (`B1_API_TOKEN`, `B1_API_ROLE`, user tokens), `GET /whoami`, `GET /audit/<case>`.
- `b1 backup` / `b1 restore` (SQLite online backup, SHA-256 file list, chain check on restore) and `b1 audit` with Task Scheduler and cron examples in `scripts/schedule/`.
- Streamlit Operations page (keys, Merkle root, audit, backup).
- GitHub Actions CI (Ubuntu and Windows, Python 3.11 and 3.12, plus a docs job), Dockerfile and compose file, pre-commit (secrets scan, private-key guard), issue and PR templates, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CITATION.cff`.
- `docs/architecture.png` rendered from the SVG (`scripts/make_architecture_png.py`).
- `scripts/check_docs.py` (relative links, repo paths and `b1 <command>` mentions) and `tests/test_version.py`.
- 41 new tests (35 in 0.1.0, 76 now).

### Changed
- Version 0.2.0. `verify_case` results gain a `merkle` key (nothing removed). `manifest` and `export` gain options; defaults and 0.1.0 behaviour are unchanged when no new option or file is used.
- `b1 serve` gains `--host`; a non-loopback host needs `B1_API_TOKEN` (exit 2 otherwise).
- All documents updated; checklist and PDF alignment counts recomputed.

### Security
- API default-deny (401) when a token is configured; constant-time token comparison; only token hashes stored.
- Backups never contain private keys or originals; restore refuses a non-empty root.

### Docs
- New `docs/docker.md` and `docs/RELEASE_NOTES_v0.2.0.md`; threat model gains T14-T20; limitations, key management, CLI and API references, data dictionary and roadmap updated.

### Not done / not verified
- No live RFC 3161 TSA was contacted; `verify-timestamp` does not validate the CMS signature or TSA chain.
- The Docker image was not built (no Docker installed). The GitHub Actions workflow and the Task Scheduler XML have not been run.
- NIST CFReDS data set not used (no readable terms found); demo video not recorded; UI screenshots predate 0.2.0 (no browser or Playwright available).
- Hardware-backed keys, blockchain anchoring, E01/EWF parsing, a server database and PyPI publishing are future work (see `docs/ROADMAP.md`).

### Also included (changes made after 0.1.0 and never released separately)
- Docs: `docs/CHECKLIST.md` (strict PDF checklist), `docs/ROADMAP.md`, `docs/USE_CASES.md`.
- Fix: validation now retains `results/split_manifest.csv`, `results/custody_events.csv` and an `expected_detail` column (PDF matrix evidence); exported reports include case-level custody events such as `SIGN_MANIFEST`.
- Feature: optional Streamlit UI (`src/b1evidence/ui/app.py`, extra `.[ui]`, `b1 ui` subcommand bound to 127.0.0.1) with dashboard, register, evidence list, sign, verify, custody log, tamper demo, reports and metrics pages; smoke tests in `tests/test_ui.py`; screenshots in `docs/screenshots/`.
- Refactor: tamper demo logic moved to `tamper.scenarios.run_demo` and shared by the CLI and UI (CLI output unchanged).
- Docs: `docs/pdf-alignment.md` traceability matrix; `docs/ui.md`; research question and lab boundary added to `docs/threat-model.md`.
- Docs: added `docs/README.md` (index), `docs/HOW_TO_RUN.md` (Windows PowerShell and Linux/macOS), `docs/troubleshooting.md`, `docs/key-management.md`, `docs/modules.md`, `docs/tamper-test-results.md`, `docs/test-corpus.md`, `docs/sample-forensic-report.md`.
- Docs: CLI reference gains option defaults and exit-code details; API reference gains error cases, curl examples and response shapes; README quickstart covers Windows and Linux/macOS.
- Docstrings added to public functions and classes that had none (no behaviour change).

## 0.1.0

- Initial full build of B1: streaming SHA-256/SHA-512 hashing, case model, read-only originals and working copies.
- Append-only, hash-chained `custody_event` table with SQLite triggers.
- Ed25519 signed canonical-JSON manifest; keys generated at runtime.
- Verification with MATCH / MISMATCH / NOT FOUND and rename detection.
- Tamper scenarios, CSV/JSON/PDF reports, CLI (`b1`), Flask API.
- Validation script, generated corpora, signed sample manifest, documentation set.
- Licence: MIT (assumed; the requester did not specify one).
