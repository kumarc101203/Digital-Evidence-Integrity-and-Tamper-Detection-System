# B1 checklist: every requirement in B1.pdf

Independent re-check of the repository against the two PDF pages (handbook pages 3 and 4). Each item was verified by running the code or reading it, not copied from [pdf-alignment.md](pdf-alignment.md). A box is ticked only when the requirement is satisfied; "(adapted)" marks a deliberate, documented difference that still meets the PDF's purpose.

## Verdict

**Not everything is done.** Counts from `(Select-String -Path docs/CHECKLIST.md -Pattern '^- \[x\]').Count` and the same with `^- \[ \]`: **147 items ticked, 14 unticked, 161 in total** (version 0.2.0).

Open items needed by the PDF (all need the user): the NIST CFReDS data set and its record, the smallest-subset download, reading the CFReDS terms, M1 access terms, the M4 GitHub release and the short demo video. All code, test, documentation and metric requirements of the PDF are met.

Open optional items: hardware-backed keys and blockchain anchoring (design notes in [ROADMAP.md](ROADMAP.md)), plus 0.2.0 items that were written but not run here: live RFC 3161 TSA, Docker build, GitHub Actions run, Task Scheduler import and refreshed UI screenshots.

CFReDS items are one piece of work: pick a set, read its terms, download the smallest subset, fill `data/README.md`. The site answered during the build but no readable dataset terms were found, so nothing was taken. The release and demo video need the user's account and screen recorder.

## How this was verified

Fresh virtual environment (Python 3.11.9, Windows), `pip install -e ".[dev,ui]"`, then:

| Check | Result |
|---|---|
| `pytest -q` | 76 passed (0.2.0; fresh run in this revision) |
| `python scripts/validate.py` | `RESULT: PASS`; 150/150 tamper attempts detected and 0/60 false mismatches per corpus, two corpora (0.2.0 run) |
| `python scripts/check_docs.py` | `docs OK` |
| 0.2.0 CLI walk on a temporary root: `hash --expect-sha256`, `keys`, `rotate-key`, `verify`, `user add`, reviewer refused for `register`, `audit`, `backup`, `restore` refusal | All as expected; see section 17 |
| CLI walk-through on a clean workspace: `init`, `keygen`, `register` x2, `list`, `manifest`, `verify`, `chain-check`, `export --format all`, `tamper-demo`, `copy` | All as expected; exit codes 0 |
| Manual tamper of a real original (append bytes; rename) | `MISMATCH/MODIFIED` and `NOT FOUND/RENAMED`, exit 1, file left as found (not repaired), chain still valid |
| SQL `UPDATE` and `DELETE` on `custody_event` | Both aborted by triggers |
| Flask API on a live port: `POST /evidence`, `GET /evidence`, `/verify`, `/export`, `/chain` | All answered correctly |
| Streamlit UI via `b1 ui` (checked at 0.1.0; 0.2.0 covered by `tests/test_ui.py` only) | Server started, `/_stcore/health` returned `ok`, page served; UI logic covered by `tests/test_ui.py`. Pages were not clicked through by hand in this check |
| Generated PDF report text read back | Evidence ids, hashes, times, result, custody chain, tool version, limitations present |
| `samples/demo_case.manifest.json` against `samples/demo_public_key.pem` | Signature valid |
| `git ls-files` for keys, databases, workspace data | Only `samples/demo_public_key.pem` (public) |

Two defects against the PDF were found and fixed in this revision (see the items marked "fixed here"): the validation run kept no input hashes, split manifest or ledger (matrix "evidence to retain"), and exported reports left out the `SIGN_MANIFEST` custody event, so event ids had a gap.

## 1. Objective, stack, prerequisites

- [x] Registry that hashes collected files (`b1 register`, `ingest/hashing.py`)
- [x] Registry records custody events (`custody_event` table, `custody/ledger.py`)
- [x] Detects changes between acquisition and later verification (`b1 verify`)
- [x] Scope suits a 3-4 week foundation project (one package, three runtime libraries plus reportlab)
- [x] Python 3 (`requires-python >=3.11`)
- [x] hashlib (SHA-256 and SHA-512 in one pass)
- [x] cryptography, Ed25519 (`manifest/keys.py`, `signing.py`)
- [x] SQLite (`custody/db.py`)
- [x] FastAPI or Flask: Flask (adapted, PDF allows either)
- [x] pytest (76 tests at 0.2.0)
- [x] Optional Streamlit: `b1 ui`, extra `.[ui]`, health check passed
- [x] Prerequisites (Python, file I/O, SHA-256, SQL, CLI) are all that [HOW_TO_RUN.md](HOW_TO_RUN.md) assumes

## 2. Primary data plan and architecture

- [x] Self-created benign corpus (`scripts/generate_corpus.py`: txt, log, csv, png, zip, bin; 20 files generated in the walk-through)
- [ ] One documented NIST CFReDS image or file set added. **Not done:** none chosen or downloaded; `data/README.md` section 2 is a placeholder. Needs the user.
- [x] Originals kept read-only (`S_IREAD` on the stored copy; Windows write attempt was denied) and work done on verified copies (`b1 copy`)
- [x] Flow evidence files -> hash + metadata -> signed manifest -> custody ledger -> verify + report is implemented and drawn in [architecture.md](architecture.md) (adapted: ledger is written from registration on, the manifest signs its head)

## 3. A. Data acquisition

- [x] A1: `data/README.md` exists and records source, release, access date, licence, size, SHA-256, schema, labels, time zone and limitations for the generated corpus
- [ ] A1 for a real dataset: CFReDS fields filled in. **Not done:** fields are TODO because no set was chosen. Needs the user.
- [ ] A2: download the smallest suitable subset first. **Not done:** nothing downloaded (depends on the CFReDS choice). Needs the user.
- [x] A3: originals unchanged, analysis on copies (verify only reads; registration copies; `test_unchanged_is_match_and_files_untouched`)
- [x] A4: answer keys kept apart from inputs (scenario truth lives in `results/tamper_results.csv`; corpus files carry no labels)
- [x] A5: no restricted data, secrets, personal records or raw evidence committed (`.gitignore`, `test_no_private_key_in_repo`, `git ls-files` checked)
- [ ] Official resource NIST CFReDS: read description and terms before selecting. **Not done:** no set selected. Needs the user.
- [x] Official resource NIST SP 800-86 used as background; its 2006 age is stated in [limitations.md](limitations.md) item 10

## 4. B1: case model

- [x] `case_id`
- [x] `evidence_id`
- [x] `source`
- [x] `examiner`
- [x] `acquisition_utc`
- [x] `timezone` (validated as UTC or an IANA name)
- [x] `original_name`
- [x] `stored_name`
- [x] `byte_size`
- [x] `media_type`
- [x] `sha256`
- [x] `sha512` (stored in the `evidence` table, the signed manifest, CSV and JSON reports)
- [x] `notes`
- [x] All 13 columns confirmed with `PRAGMA table_info(evidence)` and in the signed manifest entries
- [x] Evidence metadata (SQLite) is separate from evidence bytes (`evidence_original_readonly/`)

## 5. B2: safe evidence

- [x] `evidence_original_readonly/` created (`b1 init`)
- [x] `working_copies/` created
- [x] `manifests/` created
- [x] `reports/` created
- [x] Known benign files used first (generated corpus)
- [x] Source and licence recorded per item (`--source`, `data/README.md`); no downloaded image exists, so the mechanism is present but unused
- [x] Supplied source file never modified (registration copies it; source opened read-only)

## 6. B3: streaming hashing

- [x] Files opened in binary mode (`open(path, "rb")`)
- [x] Fixed 1 MiB chunks (`CHUNK_SIZE = 1 << 20`, `test_multi_chunk_and_boundary`)
- [x] No full read into memory (`while chunk := f.read(chunk_size)`)
- [x] Size and hash recorded before registration (hash of source and copy computed before the insert)

## 7. B4: custody log

- [x] Table named `custody_event`
- [x] Columns exactly `event_id, evidence_id, actor, action, timestamp_utc, reason, previous_event_hash, event_hash` (`PRAGMA table_info` returned these eight, in this order)
- [x] Event hash covers the previous event hash (`_HASHED` includes `previous_event_hash`)
- [x] Alteration detectable (`validate_chain`; the validation script edits an event and the chain is rejected)
- [x] Reordering detectable (event id gap or reorder check; `tests/test_custody.py`)
- [x] Update blocked (trigger `custody_event_no_update`; live `UPDATE` aborted)
- [x] Delete blocked (trigger `custody_event_no_delete`; live `DELETE` aborted; no update/delete code path in the application)

## 8. B5: signed manifest

- [x] Ed25519 key pair generated (`b1 keygen`)
- [x] Canonical JSON manifest (`manifest/canonical.py`)
- [x] Manifest signed (`signature_b64`, `algorithm`, `key_id` in the envelope; altered manifest rejected)
- [x] Public key stored separately (`keys/<key_id>.pub.pem`)
- [x] Key identifier stored separately (`keys/key_id.txt`; also recorded in each manifest)
- [x] Key backup and rotation documented ([key-management.md](key-management.md)); rotation also has a command since 0.2.0 (`b1 rotate-key`)
- [x] No private key in source (generated at runtime; git-ignored; test; `git ls-files` shows only the demo public key)

## 9. B6: verification workflows

- [x] Register (CLI `register`, API `POST /evidence`, UI)
- [x] List (CLI `list`, API `GET /evidence`, UI)
- [x] Verify (CLI `verify`, API `GET /verify/<case>`, UI)
- [x] Export (CLI `export`, API `GET /export/<case>`, UI)
- [x] Recalculates the hash and compares with the signed manifest (verifier uses manifest values, not the database)
- [x] Returns MATCH
- [x] Returns MISMATCH (`MODIFIED`, `TRUNCATED`)
- [x] Returns NOT FOUND (`MISSING`, `RENAMED`)
- [x] Never silently repairs evidence (appended file stayed modified after verify; verifier has no write path)

## 10. B7: controlled tampering

- [x] Disposable copies only (guard file `.b1_disposable`; `test_guard_refuses_original_root`)
- [x] Change one byte (`flip_byte` -> `MISMATCH/MODIFIED`)
- [x] Truncate a file (`truncate` -> `MISMATCH/TRUNCATED`)
- [x] Rename a file (`rename` -> `NOT FOUND/RENAMED`)
- [x] Replace with another file (`replace` -> `MISMATCH/MODIFIED`)
- [x] Delete a file (`delete` -> `NOT FOUND/MISSING`)
- [x] Content changes detected (150/150 per corpus)
- [x] Rename distinguished from byte-level modification (different status and detail; confirmed by hand on a real original)

## 11. B8: case reports

- [x] PDF report (`DEMO_report.pdf`, text read back)
- [x] CSV report (`DEMO_report.csv`; evidence rows only, see note below)
- [x] Evidence identifiers
- [x] Hashes (SHA-256 and SHA-512 in CSV/JSON; SHA-256 in the PDF table)
- [x] Timestamps
- [x] Custody events (PDF and JSON; fixed here: the `SIGN_MANIFEST` case-level event was missing, leaving a gap in event ids)
- [x] Verification result
- [x] Tool version (PDF header, JSON)
- [x] Limitations (PDF and JSON)
- [x] Machine-readable JSON export (`--format json`, `GET /export`)

Note: the CSV has no custody events, tool version or limitations. The PDF says "PDF/CSV", and the PDF and JSON files carry the full content, so this is accepted.

## 12. Milestones

- [x] M1 research question, threat model, dataset source/release, ground truth and lab boundary written ([threat-model.md](threat-model.md), `data/README.md`)
- [ ] M1 access terms of the selected dataset. **Not done:** no CFReDS set, so no terms were reviewed. Needs the user.
- [x] M2 environment set up, one small sample ingested, provenance preserved, first end-to-end run (clean-venv walk-through)
- [x] M3 core functions, analyst output (CLI, UI, reports), tests for normal and negative cases (76 tests at 0.2.0)
- [x] M4 held-out experiment run, metrics measured, reproducible demo and report
- [ ] M4 GitHub release. **Not done:** `git ls-remote --tags origin` returns no tags and no release exists. Needs the user.

## 13. C. Validation and experiment design

- [x] 20-50 files of varied sizes (30 per corpus, 7 B to 16 MB)
- [x] Hash throughput in MB/s (75.5 and 89.1 on the 0.2.0 run)
- [x] Verification time (0.30 s and 0.29 s on the 0.2.0 run)
- [x] Mismatch detection rate (100.0 %)
- [x] False mismatch rate on unchanged files (0.0 % over 60 checks per corpus)
- [x] Manifest signature verification (valid passes, altered rejected)
- [x] Custody-chain validation (valid passes, altered rejected)
- [x] Target 100 % detection for deliberate alterations, claim limited to tested cases ([limitations.md](limitations.md) item 8)
- [x] Matrix row 1, benign baseline: normal files give MATCH with no alert; evidence retained: input hashes and per-file checks (`results/split_manifest.csv`, fixed here), run config (`metrics.json` seed, count, chunk size), baseline ledger (`results/custody_events.csv`, fixed here)
- [x] Matrix row 2, controlled scenario: expected result produced and linked to the source file; evidence retained: scenario truth (`expected_detail` column, fixed here), evidence ids and output in `results/tamper_results.csv`, event ids in `results/custody_events.csv`
- [x] Matrix row 3, tamper / malformed / missing input: flagged, not accepted (altered manifest, altered event, invalid ids, deleted and renamed files); evidence retained: `tests/`, `results/tamper_results.csv`, `results/metrics.json`
- [x] Matrix row 4, held-out second capture: seed 2 corpus, never tuned on (adapted: a second generated corpus, not a second real acquisition); evidence retained: split manifest with roles, metrics, false-positive review (`unchanged_check_1/2` columns)

## 14. D. Repository structure

- [x] `README.md`
- [x] `docs/architecture.png` (2000x800, rendered from `docs/architecture.svg` by `scripts/make_architecture_png.py` in 0.2.0)
- [x] `docs/threat-model.md`
- [x] `data/README.md`
- [x] `configs/` (`b1.toml`)
- [x] `src/ingest` (as `src/b1evidence/ingest`)
- [x] `src/normalize` (adapted: named `custody`, which does the ledger work)
- [x] `src/detect_or_analyze` (adapted: named `verify`)
- [x] `src/report` (as `src/b1evidence/report`)
- [x] `tests/`
- [x] `notebooks/` (exists, holds only a README explaining why no notebooks are used)
- [x] `results/`
- [x] `requirements.txt or pyproject.toml` (`pyproject.toml`)
- [x] `.gitignore`

## 15. E. Deliverables and definition of done

- [x] GitHub repository (`origin`, branch `main`)
- [x] Architecture diagram (SVG)
- [x] Data dictionary ([data-dictionary.md](data-dictionary.md))
- [x] Signed sample manifest (`samples/demo_case.manifest.json`, signature verified with `samples/demo_public_key.pem`)
- [x] Test corpus description ([test-corpus.md](test-corpus.md))
- [x] Unit tests
- [x] Tamper-test results ([tamper-test-results.md](tamper-test-results.md))
- [x] Sample forensic report ([sample-forensic-report.md](sample-forensic-report.md), `samples/demo_report.*`)
- [x] Setup guide ([setup-guide.md](setup-guide.md))
- [ ] Short demo video. **Not done:** no recording exists; `docs/screenshots/` is only a stand-in. Needs the user.
- [x] Definition of done: a clean machine reproduces the demo from the README (fresh venv, commands run; Linux/macOS not run)
- [x] Definition of done: the dataset manifest identifies every source (only generated data is used)
- [x] Definition of done: tests pass
- [x] Definition of done: metrics can be regenerated (`scripts/validate.py`)
- [x] Definition of done: known failures and limitations documented ([limitations.md](limitations.md))
- [x] Definition of done: no restricted input or secret committed

## 16. Safety, ethics, limits and extensions

- [x] "A hash does not prove authorship, lawful acquisition or truthfulness" stated ([limitations.md](limitations.md) item 1, every report)
- [x] "Append-only is not immutable without access controls, backups and audit protections" stated (limitations item 2, threat model)
- [x] Extension: role-based authorization (0.2.0, opt-in `users.json`; CLI actor is still declared text, API tokens bind identity)
- [ ] Extension: hardware-backed key storage. **Not done:** keys are PEM files. Optional; design note in [ROADMAP.md](ROADMAP.md).
- [x] Extension: external timestamping (0.2.0, RFC 3161 request and token check, mock-tested; no live TSA contacted, CMS and TSA chain not validated)
- [x] Extension: Merkle tree (0.2.0, signed root and inclusion proofs over custody events; the linear chain stays)
- [ ] Extension: blockchain anchoring. **Not done.** Optional, "separate extension"; design note in [ROADMAP.md](ROADMAP.md).

## 17. Extensions added in 0.2.0 (beyond the PDF)

- [x] Merkle root signed in the manifest; `b1 verify` prints `merkle: ok` (CLI walk and `tests/test_merkle.py`)
- [x] `b1 merkle-proof` prints a proof that verifies
- [x] Detached report signature (`export --sign`) checked by `b1 verify-report` (`report signature: VALID`)
- [x] `b1 rotate-key`: old key retired, old manifest still verifies (`MATCH`, signature VALID)
- [x] `b1 hash --expect-sha256` with a wrong value exits 1
- [x] RBAC: reviewer refused for `register` (exit 2); last admin protected (`tests/test_rbac.py`)
- [x] API bearer token: 401 without token, 403 by role (`tests/test_api_auth.py`)
- [x] `b1 audit` writes `audit_<utc>.json`, exit 0 on PASS
- [x] `b1 backup` writes the files and `backup_manifest.json`; `restore` refuses a root that has a database; successful restore covered by `tests/test_backup.py`
- [x] CI workflow, Dockerfile, compose file and pre-commit config written; YAML parses and `pre-commit run --all-files` passed (reported by the infrastructure step)
- [ ] RFC 3161 token obtained from a real TSA. **Not done:** no TSA was contacted; mock only. Optional.
- [ ] Docker image built. **Not done:** Docker is not installed here.
- [ ] GitHub Actions run green. **Not done:** needs a push; not run.
- [ ] Task Scheduler XML imported with `schtasks`. **Not done:** untested.
- [ ] UI screenshots refreshed for 0.2.0. **Not done:** no browser or Playwright.

## Differences from pdf-alignment.md

[pdf-alignment.md](pdf-alignment.md) counts 57 broad rows; this file splits them into finer items, so the totals differ. The two files agree on the open items (CFReDS, demo video, GitHub release). This file is stricter in two places: the validation evidence-retention gaps (now fixed) were found, and the five optional extensions plus the 0.2.0 items that were written but not run are listed as separate lines so they are not forgotten.
