# Sample forensic report and signed manifest

The `samples/` directory holds one complete, real output of the tool for a small case, so a reader can inspect the formats without running anything.

| File | Content |
|---|---|
| `samples/demo_case.manifest.json` | Signed manifest envelope for case `DEMO-001` (6 evidence items). |
| `samples/demo_public_key.pem` | Ed25519 public key, key id `93a62d0c88a644b5`. |
| `samples/demo_report.json` | Full report: evidence rows, verification results, signature and chain status, custody events, limitations. |
| `samples/demo_report.csv` | One row per evidence item with its hashes and `verify_status`/`verify_detail`. |
| `samples/demo_report.pdf` | The same report as a PDF (about 5.5 KB). |

The files were built by `scripts/make_sample.py` from six small corpus files (seed 7). The signing key was a throwaway; its private half was discarded, so the manifest can be verified but not re-signed. Regenerating `samples/` replaces all files and the public key.

## Case contents

| Evidence id | Original name | Bytes | SHA-256 (first 16 hex) | Result |
|---|---|---:|---|---|
| DEMO-E01 | s7_01_log.log | 1,024 | `bad91d192a8c9db9` | MATCH / UNCHANGED |
| DEMO-E02 | s7_02_data.csv | 4,096 | `ff9323196c16f163` | MATCH / UNCHANGED |
| DEMO-E03 | s7_03_image.png | 65,057 | `35b3392cb6908472` | MATCH / UNCHANGED |
| DEMO-E04 | s7_09_image.png | 120 | `1c3d9913c71046e6` | MATCH / UNCHANGED |
| DEMO-E05 | s7_10_bundle.zip | 1,508 | `c345aabbad32bf7f` | MATCH / UNCHANGED |
| DEMO-E06 | s7_11_blob.bin | 4,096 | `2f65ea253faefe5b` | MATCH / UNCHANGED |

Signature `VALID` (key `93a62d0c88a644b5`), chain `OK`. The manifest records `event_count` 6 and a `chain_head`; the report lists 12 custody events (6 `REGISTER` and 6 `VERIFY`), because the verification ran after the manifest was signed.

## Report structure

`demo_report.json` top-level keys: `case_id`, `generated_utc`, `tool_version`, `signature` (`status`, `key_id`, `reason`), `chain` (`ok`, `first_bad_event_id`, `reason`), `evidence`, `verification`, `custody_events`, `limitations`. Field meanings are in [data-dictionary.md](data-dictionary.md). The CSV columns are `case_id, evidence_id, original_name, stored_name, byte_size, media_type, sha256, sha512, acquisition_utc, timezone, examiner, source, notes, verify_status, verify_detail`.

The five limitation statements printed in every report are the same text as in [limitations.md](limitations.md): a hash match does not prove authorship; append-only needs OS controls and backups; the chain cannot prove the state before registration; timestamps are not externally attested; the read-only attribute can be cleared.

## Verify the sample yourself

From the repository root with the venv active:

```
python -c "from b1evidence.manifest.signing import read_envelope, verify_envelope; from b1evidence.manifest.keys import load_public; print(verify_envelope(read_envelope('samples/demo_case.manifest.json'), load_public('samples/demo_public_key.pem')))"
```

Expected: `(True, 'ok')`. Changing any character of the manifest body (for example the `case_id`) gives `(False, 'signature does not match manifest content')`. `tests/test_samples.py` runs both checks.

## Produce a report of your own

Follow [HOW_TO_RUN.md](HOW_TO_RUN.md), steps 7 to 11. Reports are written to `workspace/reports/<case>_report.{csv,json,pdf}`.
