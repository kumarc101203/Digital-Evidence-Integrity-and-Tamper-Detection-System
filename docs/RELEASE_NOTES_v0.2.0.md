# B1 v0.2.0 release notes

Date: 2026-11-28. Repository: https://github.com/kumarc101203/Digital-Evidence-Integrity-and-Tamper-Detection-System

0.2.0 extends the 0.1.0 prototype with stronger integrity evidence, opt-in access control, operations tooling and project infrastructure. Nothing changes unless you use a new option or file: 0.1.0 manifests still verify, and RBAC and API authentication are off by default.

## Added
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

## Changed
- Version 0.2.0. `verify_case` results gain a `merkle` key (nothing removed). `manifest` and `export` gain options; defaults and 0.1.0 behaviour are unchanged when no new option or file is used.
- `b1 serve` gains `--host`; a non-loopback host needs `B1_API_TOKEN` (exit 2 otherwise).
- All documents updated; checklist and PDF alignment counts recomputed.

## Security
- API default-deny (401) when a token is configured; constant-time token comparison; only token hashes stored.
- Backups never contain private keys or originals; restore refuses a non-empty root.

## Docs
- New `docs/docker.md` and `docs/RELEASE_NOTES_v0.2.0.md`; threat model gains T14-T20; limitations, key management, CLI and API references, data dictionary and roadmap updated.

## Not done / not verified
- No live RFC 3161 TSA was contacted; `verify-timestamp` does not validate the CMS signature or TSA chain.
- The Docker image was not built (no Docker installed). The GitHub Actions workflow and the Task Scheduler XML have not been run.
- NIST CFReDS data set not used (no readable terms found); demo video not recorded; UI screenshots predate 0.2.0 (no browser or Playwright available).
- Hardware-backed keys, blockchain anchoring, E01/EWF parsing, a server database and PyPI publishing are future work (see `docs/ROADMAP.md`).


## Upgrade notes

- `pip install -e ".[dev,ui]"`, then `pytest` (76 passed) and `python scripts/validate.py` (`RESULT: PASS`).
- New manifests include `merkle_root`. Re-run `b1 manifest` for a case to add it; old manifests keep verifying.
- To turn RBAC on: `b1 user add --name <you> --role admin`. To turn it off: delete `<root>/users.json`.
- Set `B1_API_TOKEN` before `b1 serve` to require a bearer token.

## Honest limits of this release

See [limitations.md](limitations.md). Highlights: the CLI actor is declared text, timestamp checks are shallow, backups exclude originals, and several items above were written but not executed in the build environment.

## Verification run for this release

`pytest -q`: 76 passed. `scripts/validate.py`: `RESULT: PASS`, 150/150 detected, 0/60 false mismatches per corpus. `scripts/check_docs.py`: `docs OK`. Details in [test-and-validation-report.md](test-and-validation-report.md).
