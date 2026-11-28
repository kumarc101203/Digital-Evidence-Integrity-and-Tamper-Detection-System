# Test and validation report

Environment of the committed results: b1evidence 0.2.0, Python 3.11.9, Windows. Regenerate everything with:

```powershell
pytest
python scripts\validate.py
```

`scripts/validate.py` exits 0 only if detection is 100%, false mismatches are 0 and all signature and chain checks pass.

## Unit and integration tests (`pytest`, 76 tests; 3 need the `ui` extra)

| File | Covers |
|---|---|
| `tests/test_hashing.py` | Known SHA-256/SHA-512 vectors, empty file, exact 1 MiB boundary and multi-chunk files against `hashlib`. |
| `tests/test_custody.py` | UPDATE and DELETE blocked by triggers; altered event, wrong previous hash, deleted middle row and tail truncation (against signed head) fail chain validation. |
| `tests/test_manifest.py` | Sign and verify, altered manifest, altered signature, wrong key, canonical ordering, key overwrite refused, no `PRIVATE KEY` text in the repo. |
| `tests/test_registry.py` | Hashes equal an independent computation, stored file read-only, source unchanged, duplicate and invalid IDs/timezone rejected, working copy logged. |
| `tests/test_verify.py` | Unchanged is `MATCH` and files are byte-identical afterwards; flip byte, truncate, rename, replace, delete give the expected status and detail; rename differs from modification; altered manifest gives `INVALID`; altered custody event is reported by chain validation. |
| `tests/test_tamper.py` | Tamper functions refuse the real root; disposable copy has no private key; restore after rename. |
| `tests/test_report.py` | CSV and JSON parse and contain all evidence and hashes; JSON has tool version and limitations; PDF starts with `%PDF`. |
| `tests/test_cli.py`, `tests/test_api.py` | End-to-end CLI and API, exit codes, path traversal rejected with 400. |
| `tests/test_ui.py` | Skipped without Streamlit. Imports the UI module and, with `streamlit.testing.v1.AppTest`, renders the dashboard on a signed test case and runs Verify, expecting `MATCH`. |
| `tests/test_merkle.py`, `tests/test_timestamp.py`, `tests/test_keys.py` | Merkle root, proofs and tamper rejection; RFC 3161 request, mock TSA and token check; key rotation keeps old public keys. |
| `tests/test_cli_new.py`, `tests/test_serve.py`, `tests/test_version.py` | New CLI commands and exit codes; `serve --host` guard; version string agrees across `pyproject.toml`, `__init__.py` and `CITATION.cff`. |
| `tests/test_rbac.py`, `tests/test_api_auth.py` | Roles, permissions, last-admin protection; API with and without `B1_API_TOKEN`, 401, 403, `/whoami`. |
| `tests/test_backup.py`, `tests/test_audit.py` | Backup, restore refusals, chain check after restore; audit report and exit codes. |
| `tests/test_samples.py` | Committed sample manifest verifies with the committed public key and fails after alteration. |

## Experiment matrix

| Row | What was run | Evidence retained |
|---|---|---|
| Baseline | Register 30 generated files, sign, verify twice | `results/metrics.md`, `results/split_manifest.csv` (input hashes, per-file unchanged checks), `results/custody_events.csv` (ledger) |
| Known positive / controlled | Five tamper scenarios on every file (150 attempts) on disposable copies | `results/tamper_results.csv` (scenario truth in `expected_detail`) |
| Tamper, malformed, missing input | Altered manifest, altered custody event, deleted and renamed files, invalid IDs | `tests/test_verify.py`, `tests/test_manifest.py`, `tests/test_custody.py`, `results/metrics.json` |
| Held-out / second capture | A second corpus (seed 2), no tuning | Second column of `results/metrics.md`; role per file in `results/split_manifest.csv` |

## Metrics (from `results/metrics.md`)

| Metric | Corpus 1 (seed 1) | Corpus 2 (seed 2, held-out) |
|---|---|---|
| Files | 30 | 30 |
| Total bytes | 59,112,826 | 60,844,482 |
| Hash throughput (MB/s, SHA-256 + SHA-512) | 75.5 | 89.1 |
| Verification time, all files (s) | 0.303 | 0.289 |
| Tamper attempts / detected | 150 / 150 | 150 / 150 |
| Detection rate | 100% | 100% |
| Unchanged-file checks / false mismatches | 60 / 0 | 60 / 0 |
| False mismatch rate | 0% | 0% |
| Valid manifest signature passes | yes | yes |
| Altered manifest rejected | yes | yes |
| Valid chain passes | yes | yes |
| Altered custody event rejected | yes | yes |

Throughput is for hashing both digests in one pass with a warm cache, so it is machine dependent; the verification time is similarly warm-cache. Rerunning changes these numbers but not the pass criteria.

A detection counts only when the status is not `MATCH` **and** the detail is the expected one (`MODIFIED` for flip and replace, `TRUNCATED`, `RENAMED`, `MISSING`), so a rename is never counted as a modification.

## Claim

The target of 100% detection is claimed only for the tested cases: one flipped bit at the middle byte, truncation to half length, rename, replacement with inverted content of equal size, and deletion, on 60 generated benign files of 7 bytes to about 16 MB. See [limitations](limitations.md).

## Run for 0.2.0

Fresh run on Windows, Python 3.11.9, virtual environment `pip install -e ".[dev,ui]"`:

| Check | Result |
|---|---|
| `python -m pytest -q` | 76 passed |
| `python scripts/validate.py` | `RESULT: PASS`; 150/150 detected, 0/60 false mismatches per corpus |
| `python scripts/check_docs.py` | `docs OK` |
| Manual CLI walk on a temporary root | `hash --expect-sha256` wrong value: exit 1; `keys` and `rotate-key`: old key retired, `verify` still MATCH with Merkle and signature OK; `user add`, reviewer refused for `register` (exit 2); `audit` PASS and report written; `backup` wrote 5 files; `restore` into a root with a database refused (exit 2) |
| Not run here | Live RFC 3161 TSA, Docker build, GitHub Actions run, `schtasks` import of the XML, Linux/macOS |

Throughput changed from the 0.1.0 table because the hardware load differed on this run; the pass criteria are unchanged.
