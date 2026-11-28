# Tamper test results

Source data: `results/tamper_results.csv` (300 rows, columns `run, seed, evidence_id, scenario, action, expected_detail, status, detail, detected_as_expected`), written by `python scripts/validate.py`. Environment: b1evidence 0.2.0, Python 3.11.9, Windows.

## Method

1. Generate a corpus (seed 1 for `baseline_and_tamper`, seed 2 for `held_out_second_corpus`, 30 files each).
2. Register all files, sign the manifest, verify (all `MATCH`).
3. Copy the workspace to a disposable directory (marker `.b1_disposable`, no private key).
4. For each file and each scenario: apply the scenario to the copy, run `verify_case`, record the result, restore the file.
5. A row counts as detected only if `status` is not `MATCH` **and** `detail` equals the expected detail for that scenario. A rename reported as a modification would not count.

The real workspace is never touched. The tamper functions refuse any directory without the marker file.

## Scenarios and results

| Scenario | What is done to the file | Expected status / detail | Attempts (2 corpora) | Detected |
|---|---|---|---:|---:|
| `flip_byte` | Flip the lowest bit of the middle byte | `MISMATCH` / `MODIFIED` | 60 | 60 |
| `truncate` | Cut the file to half its length | `MISMATCH` / `TRUNCATED` | 60 | 60 |
| `rename` | Rename to `renamed_<stored name>` | `NOT FOUND` / `RENAMED` | 60 | 60 |
| `replace` | Overwrite with inverted bytes of the same size | `MISMATCH` / `MODIFIED` | 60 | 60 |
| `delete` | Delete the file | `NOT FOUND` / `MISSING` | 60 | 60 |
| **Total** | | | **300** | **300** |

Per corpus: 150 attempts, 150 detected (100%), and 60 unchanged-file checks with 0 false mismatches. Also checked per corpus: a valid signature passes, an altered manifest is rejected, a valid chain passes, an altered custody event is rejected (`results/metrics.md`).

## Example run (`b1 tamper-demo`, two-file demo case)

```
flip_byte  flipped lowest bit of byte 1024                    -> MISMATCH / MODIFIED (detected)
truncate   truncated to 1024 bytes                            -> MISMATCH / TRUNCATED (detected)
rename     renamed to renamed_E01__s1_00_doc.txt              -> NOT FOUND / RENAMED (detected)
replace    replaced with different content of the same size   -> MISMATCH / MODIFIED (detected)
delete     deleted                                            -> NOT FOUND / MISSING (detected)
```

Exit code 0. `tamper-demo` exits 1 if any scenario goes undetected.

## Manual tamper example

Appending the text `tampered` to a copy of `E01` and verifying that copy gave `MISMATCH  MODIFIED   E01`, `E02` stayed `MATCH`, the signature was `VALID` (the manifest is untouched), the chain was `OK`, and the exit code was 1. The real workspace still verified `MATCH` with exit code 0.

## Other tamper checks (pytest)

| Attack | Test | Result |
|---|---|---|
| Edit a manifest field | `tests/test_verify.py`, `tests/test_manifest.py` | Signature `INVALID` |
| Edit the signature, use the wrong key | `tests/test_manifest.py` | Rejected |
| Change, delete a middle event, or point to a wrong previous hash | `tests/test_custody.py` | Chain `BROKEN` at the event |
| Remove tail events after the signed head | `tests/test_custody.py` | Detected against the signed head |
| `UPDATE` or `DELETE` on `custody_event` | `tests/test_custody.py` | Aborted by trigger |
| Run a tamper function on a non-disposable root | `tests/test_tamper.py` | Refused |

## Scope of the claim

100% detection holds for these five scenarios on 60 generated benign files. It does not cover metadata-only changes (timestamps, NTFS alternate data streams), tail truncation of the database after the last signed manifest, or replacement of `custody.db` together with all manifests. See [limitations.md](limitations.md) and [threat-model.md](threat-model.md).
