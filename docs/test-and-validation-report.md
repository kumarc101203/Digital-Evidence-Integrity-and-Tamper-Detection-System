# Test and validation report

Environment of the committed results: b1evidence 0.1.0, Python 3.11.9, Windows. Regenerate everything with:

```powershell
pytest
python scripts\validate.py
```

`scripts/validate.py` exits 0 only if detection is 100%, false mismatches are 0 and all signature and chain checks pass.

## Unit and integration tests (`pytest`, 35 tests; 2 need the `ui` extra)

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
| Hash throughput (MB/s, SHA-256 + SHA-512) | 91.6 | 121.7 |
| Verification time, all files (s) | 0.208 | 0.219 |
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
