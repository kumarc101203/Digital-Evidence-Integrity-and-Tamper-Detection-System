# PDF alignment: B1 specification vs this repository

Every requirement in `B1.pdf` (handbook pages 3 and 4; the PDF is not redistributed) is listed below with its status and where to check it. Statuses:

- **Done**: implemented as written.
- **Adapted**: met with a deliberate, documented change.
- **Partial**: some of it is done; the rest is a user to-do.
- **Not done**: nothing in the repository covers it.

Claims were checked against the code and by running `pytest` (76 passed at 0.2.0; 35 at 0.1.0), `python scripts/validate.py` (`RESULT: PASS`) and the Streamlit app in a fresh virtual environment on Windows, Python 3.11.9.

## Summary

| Status | Count |
|---|---|
| Done | 49 |
| Adapted | 3 |
| Partial | 3 |
| Not done | 2 |
| **Total** | **57** |

Real gaps (all need the user, not code): one NIST CFReDS data set (placeholder only, reason recorded), the short demo video and the GitHub release. Key backup and rotation are documented and, since 0.2.0, rotation has a command (`b1 rotate-key`). The strict tick-box count is in [CHECKLIST.md](CHECKLIST.md).

## Header, objective, stack, prerequisites, data plan

| # | PDF requirement | Status | Evidence | Note |
|---|---|---|---|---|
| 1 | Objective: registry that hashes files, records custody events, detects changes between acquisition and verification | Done | `b1 register`, `b1 verify`, `src/b1evidence/` | |
| 2 | Duration 3-4 weeks, foundation level | Done | n/a | Scope kept small: one package, stdlib plus 3 runtime dependencies. |
| 3 | Python 3 | Done | `pyproject.toml` `requires-python = ">=3.11"` | |
| 4 | hashlib | Done | `src/b1evidence/ingest/hashing.py` | |
| 5 | cryptography (Ed25519) | Done | `src/b1evidence/manifest/keys.py`, `signing.py` | |
| 6 | SQLite | Done | `src/b1evidence/custody/db.py` | |
| 7 | FastAPI or Flask | Adapted | `src/b1evidence/api/app.py` | Flask chosen (the PDF allows either); reason in [design-decisions.md](design-decisions.md). |
| 8 | pytest | Done | `tests/`, `pytest` | |
| 9 | Optional Streamlit | Done | `src/b1evidence/ui/app.py`, `b1 ui`, [screenshots](screenshots/) | Added in this revision; optional extra `.[ui]`. |
| 10 | Prerequisites (Python, file I/O, SHA-256, SQL, CLI) | Done | [HOW_TO_RUN.md](HOW_TO_RUN.md) | Guide assumes only these skills. |
| 11 | Self-created benign corpus (documents, images, archives, logs) | Done | `scripts/generate_corpus.py` (txt, log, csv, png, zip, bin) | |
| 12 | Add one documented NIST CFReDS image or file set | Partial | `data/README.md` section 2 | Placeholder with the fields to fill. Choosing a set and reviewing its terms needs the user. |
| 13 | Keep originals read-only, work from verified copies | Done | `registry.register` sets `S_IREAD`; `b1 copy` makes hash-checked working copies | Read-only attribute is a safeguard, not a security boundary ([limitations.md](limitations.md)). |

## Architecture at a glance

| # | PDF requirement | Status | Evidence | Note |
|---|---|---|---|---|
| 14 | Flow: evidence files â†’ hash + metadata â†’ signed manifest â†’ custody ledger â†’ verify + report | Done | [architecture.md](architecture.md), `docs/architecture.svg` | The ledger is written from registration onward and the manifest signs its head; the PDF says to adapt the diagram to the design. |

## A. Data acquisition

| # | PDF requirement | Status | Evidence | Note |
|---|---|---|---|---|
| 15 | A1: `data/README.md` with source URL, dataset/release, access date, licence, size, SHA-256, schema, labels, time zone, limitations | Done | `data/README.md` section 1 | CFReDS section has the same fields as TODOs (see 12). |
| 16 | A2: download the smallest suitable subset first | Not done | `data/README.md` section 2 | Nothing was downloaded; applies once a CFReDS set is chosen. |
| 17 | A3: keep originals unchanged, analyse verified copies | Done | `tests/test_verify.py::test_unchanged_is_match_and_files_untouched`, `test_registry.py` | |
| 18 | A4: answer keys/labels apart from features | Done | `results/tamper_results.csv`; corpus files carry no labels | |
| 19 | A5: no restricted data, secrets, personal records or raw evidence committed | Done | `.gitignore`; `tests/test_manifest.py::test_no_private_key_in_repo` | Only the demo public key and demo reports are committed. |
| 20 | Official resource: NIST CFReDS, read description and terms | Partial | `data/README.md` | Same gap as 12. |
| 21 | Official resource: NIST SP 800-86 | Done | [limitations.md](limitations.md), [threat-model.md](threat-model.md) | Used as background guidance; no code requirement. |

## B. End-to-end implementation procedure

| # | PDF requirement | Status | Evidence | Note |
|---|---|---|---|---|
| 22 | B1: case model with the 13 fields | Done | `src/b1evidence/ingest/models.py`, [data-dictionary.md](data-dictionary.md) | |
| 23 | B1: metadata separate from evidence bytes | Done | SQLite `evidence` table vs files in `evidence_original_readonly/` | |
| 24 | B2: `evidence_original_readonly`, `working_copies`, `manifests`, `reports` directories | Done | `config.Paths`, `b1 init` | Created under the workspace root (default `workspace/`). |
| 25 | B2: use known benign files first | Done | generated corpus | |
| 26 | B2: record source and licence of every downloaded image | Done | `--source` per item; `data/README.md` | Nothing downloaded yet. |
| 27 | B2: never modify the supplied source image | Done | registration copies; source never opened for writing | |
| 28 | B3: binary, fixed-size chunks (1 MiB), no full read into RAM | Done | `ingest/hashing.py`, `config.CHUNK_SIZE`; `tests/test_hashing.py::test_multi_chunk_and_boundary` | |
| 29 | B3: record size and hash before registering | Done | `registry.register` hashes source and copy before the insert | |
| 30 | B4: `custody_event` table with event_id, evidence_id, actor, action, timestamp_utc, reason, previous_event_hash, event_hash | Done | `custody/db.py` | |
| 31 | B4: event hash includes previous hash; alteration or reordering detectable | Done | `custody/ledger.py`; `tests/test_custody.py` | |
| 32 | B4: restrict update/delete in the application layer | Done | SQLite triggers plus no update/delete code path; `test_update_delete_blocked` | Stronger than asked (database triggers). |
| 33 | B5: Ed25519 key pair for examiner/lab role | Done | `b1 keygen` | |
| 34 | B5: sign a canonical JSON manifest | Done | `manifest/canonical.py`, `signing.py` | |
| 35 | B5: public key and key id stored separately | Done | `keys/<key_id>.pub.pem`, `key_id.txt`; manifest records `key_id` | |
| 36 | B5: document key backup and rotation | Done | [key-management.md](key-management.md) | Documentation as the PDF asks; `b1 rotate-key` and `b1 keys` added in 0.2.0. |
| 37 | B5: never embed private keys in source | Done | keys generated at runtime; test 19 | |
| 38 | B6: API/CLI functions to register, list, verify, export | Done | CLI `register/list/verify/export`; API `POST/GET /evidence`, `/verify`, `/export`; UI pages | |
| 39 | B6: recalculate hash and compare with the signed manifest | Done | `verify/verifier.py` uses manifest values, not the DB | |
| 40 | B6: return MATCH, MISMATCH or NOT FOUND | Done | `verifier.py`, `tests/test_verify.py` | Extra `detail` field refines the status. |
| 41 | B6: do not silently repair evidence | Done | verifier only reads; `test_unchanged_is_match_and_files_untouched` | |
| 42 | B7: on disposable copies only | Done | `tamper/scenarios.py` guard file `.b1_disposable`; `test_guard_refuses_original_root` | |
| 43 | B7: change one byte, truncate, rename, replace, delete | Done | `tamper.SCENARIOS`; `b1 tamper-demo`; UI Tamper demo | |
| 44 | B7: content changes detected; rename distinguished from byte change | Done | `NOT FOUND/RENAMED` vs `MISMATCH/MODIFIED`; `test_five_tamper_scenarios` | |
| 45 | B8: PDF/CSV report with ids, hashes, timestamps, custody events, result, tool version, limitations | Done | `report/exporters.py`, `report/pdf.py`; `samples/demo_report.*` | |
| 46 | B8: machine-readable JSON export | Done | `b1 export --format json`, `GET /export/<case>` | |

## Milestones

| # | PDF requirement | Status | Evidence | Note |
|---|---|---|---|---|
| 47 | M1: research question, threat model, dataset source/release, access terms, ground truth, lab boundary | Done | [threat-model.md](threat-model.md) (research question and lab boundary section added in this revision), `data/README.md` | Access terms apply to the CFReDS gap only. |
| 48 | M2: environment, one small sample ingested, provenance, first end-to-end run | Done | [HOW_TO_RUN.md](HOW_TO_RUN.md), `samples/` | |
| 49 | M3: core functions, analyst output, tests for normal and negative cases | Done | 76 tests incl. rejections, chain breaks, wrong key, traversal, RBAC, API auth | |
| 50 | M4: held-out experiments, metrics, defect fixes, reproducible demo, report, GitHub release | Partial | `scripts/validate.py`, `results/`, [test-and-validation-report.md](test-and-validation-report.md) | No GitHub release or tag yet (user to-do). |

## C. Validation and experiment design

| # | PDF requirement | Status | Evidence | Note |
|---|---|---|---|---|
| 51 | 20-50 files of varied sizes; throughput, verification time, mismatch detection rate, false mismatch rate, signature and chain validation | Done | `scripts/validate.py` â†’ `results/metrics.json` (30 files per run, 7 B to 16 MB) | Throughput depends on the machine. |
| 52 | Target 100% detection, claim limited to tested cases | Done | 300/300 detected, 0/120 false mismatches; [limitations.md](limitations.md) item 8 | |
| 53 | Matrix rows: benign baseline, controlled scenario, tamper/malformed/missing, held-out second capture | Adapted | [test-and-validation-report.md](test-and-validation-report.md); seed 2 corpus is the held-out set | The "second capture" is a second generated corpus with no tuning, not a separate real acquisition. |

## D. Repository structure and E. Deliverables

| # | PDF requirement | Status | Evidence | Note |
|---|---|---|---|---|
| 54 | D: README, `docs/architecture.png`, `docs/threat-model.md`, `data/README.md`, `configs/`, `src/ingest`, `src/normalize`, `src/detect_or_analyze`, `src/report`, `tests/`, `notebooks/`, `results/`, `pyproject.toml`, `.gitignore` | Adapted | repo root; mapping in [design-decisions.md](design-decisions.md) | `normalize` â†’ `custody`, `detect_or_analyze` â†’ `verify`, package under `src/b1evidence/`, `notebooks/` holds only a README. `docs/architecture.png` exists since 0.2.0 (rendered from the SVG). |
| 55 | E: GitHub repository; architecture diagram; data dictionary; signed sample manifest; test corpus description; unit tests; tamper-test results; sample forensic report; setup guide | Done | GitHub `main`; `docs/architecture.svg`, `docs/architecture.png`; [data-dictionary.md](data-dictionary.md); `samples/demo_case.manifest.json`; [test-corpus.md](test-corpus.md); `tests/`; [tamper-test-results.md](tamper-test-results.md); [sample-forensic-report.md](sample-forensic-report.md); [setup-guide.md](setup-guide.md) | All present. |
| 56 | E: short demo video | Not done | [screenshots/](screenshots/) | Not producible by the build. UI screenshots exist as a stand-in; recording the video is a user to-do. |
| 57 | Definition of done: clean machine reproduces demo from README; dataset manifest identifies every source; tests pass; metrics regenerate; limitations documented; no secret committed | Done | fresh-venv run of `pip install -e ".[dev,ui]"`, `pytest`, `scripts/validate.py`; [limitations.md](limitations.md) | CFReDS not listed because none is used. |

## Safety, ethics, limitations and extensions

These are statements, not features. They are reflected as follows:

- A hash proves bytes match, not authorship, lawful acquisition or truth: [limitations.md](limitations.md) item 1 and every report's `limitations` list.
- "Append-only" is not immutable without access controls and backups: [limitations.md](limitations.md), [threat-model.md](threat-model.md) T10.
- Extensions: RBAC (opt-in), external RFC 3161 timestamping and a Merkle root are implemented in 0.2.0 with the limits stated in [limitations.md](limitations.md). Hardware-backed keys and blockchain anchoring are not implemented; design notes are in [ROADMAP.md](ROADMAP.md). The PDF labels them optional.
