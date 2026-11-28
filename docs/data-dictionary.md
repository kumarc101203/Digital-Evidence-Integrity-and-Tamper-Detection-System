# Data dictionary

## Table `evidence`

| Column | Type | Meaning |
|---|---|---|
| `case_id` | TEXT | Case identifier, `^[A-Za-z0-9_.-]{1,64}$`. |
| `evidence_id` | TEXT, primary key | Unique evidence identifier, same pattern. |
| `source` | TEXT | Free text describing where the item came from (default `unspecified`). |
| `examiner` | TEXT | Person who registered the item. |
| `acquisition_utc` | TEXT | UTC time of registration, `YYYY-MM-DDTHH:MM:SS.ffffffZ`. |
| `timezone` | TEXT | IANA zone name or `UTC` of the acquisition location (informational). |
| `original_name` | TEXT | Base name of the source file. |
| `stored_name` | TEXT, unique | `<evidence_id>__<original_name>`, the file name in `evidence_original_readonly/`. |
| `byte_size` | INTEGER | Size in bytes at registration. |
| `media_type` | TEXT | MIME type guessed from the extension, else `application/octet-stream`. |
| `sha256` | TEXT | Lower-case hex SHA-256 of the content. |
| `sha512` | TEXT | Lower-case hex SHA-512 of the content. |
| `notes` | TEXT | Free text. |

## Table `custody_event` (append-only)

| Column | Type | Meaning |
|---|---|---|
| `event_id` | INTEGER, primary key | 1, 2, 3, ... with no gaps. |
| `evidence_id` | TEXT | Evidence concerned. For `SIGN_MANIFEST` and `EXPORT` this holds the case id. |
| `actor` | TEXT | Person or component performing the action (`api` for the API). |
| `action` | TEXT | `REGISTER`, `WORKING_COPY`, `SIGN_MANIFEST`, `VERIFY`, `EXPORT`. |
| `timestamp_utc` | TEXT | UTC time of the event. |
| `reason` | TEXT | Details, for example `MATCH/UNCHANGED: scheduled verification`. |
| `previous_event_hash` | TEXT | `event_hash` of the preceding event; 64 zeros for the first. |
| `event_hash` | TEXT, unique | SHA-256 of the canonical JSON of the seven fields above (all columns except `event_hash`). |

Triggers `custody_event_no_update` and `custody_event_no_delete` abort any `UPDATE` or `DELETE`.

## Signed manifest envelope (`workspace/manifests/<case_id>.manifest.json`)

| Field | Meaning |
|---|---|
| `manifest.case_id` | Case identifier. |
| `manifest.generated_utc` | UTC time of signing. |
| `manifest.tool_version` | b1evidence version. |
| `manifest.key_id` | First 16 hex chars of SHA-256 of the raw Ed25519 public key. |
| `manifest.evidence[]` | All 13 evidence fields for every item in the case. |
| `manifest.chain_head` | `event_hash` of the last custody event before signing. |
| `manifest.event_count` | Number of custody events before signing. |
| `signature_b64` | Base64 Ed25519 signature over the canonical JSON of `manifest`. |
| `key_id`, `algorithm` | Copy of the key id; `Ed25519`. |

Canonical JSON: `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` encoded as UTF-8.

## Verification result (CLI `--json`, API `/verify/<case_id>`)

| Field | Meaning |
|---|---|
| `signature.status` | `VALID` or `INVALID`; `reason` explains. |
| `chain.ok`, `first_bad_event_id`, `reason` | Custody chain state. |
| `results[].status` | `MATCH`, `MISMATCH` or `NOT FOUND`. |
| `results[].detail` | `UNCHANGED`, `MODIFIED`, `TRUNCATED`, `RENAMED` (with `renamed_to`), `MISSING`. |
| `results[].expected_*`, `actual_*` | Manifest and observed SHA-256 and size. |
| `all_match` | Every file `MATCH`. |
| `ok` | Signature valid, chain valid and all files `MATCH`. |

## Report files (`workspace/reports/<case_id>_report.*`)

- CSV: `case_id, evidence_id, original_name, stored_name, byte_size, media_type, sha256, sha512, acquisition_utc, timezone, examiner, source, notes, verify_status, verify_detail`.
- JSON: `case_id, generated_utc, tool_version, signature, chain, evidence[], verification[], custody_events[], limitations[]`.
- PDF: same content, with tables and the limitations text.

## Result files

- `results/metrics.json` and `results/metrics.md`: validation metrics (see [test report](test-and-validation-report.md)).
- `results/tamper_results.csv`: `run, seed, evidence_id, scenario, action, expected_detail, status, detail, detected_as_expected` (`expected_detail` is the scenario truth).
- `results/split_manifest.csv`: `run, seed, role, evidence_id, name, size, sha256, unchanged_check_1, unchanged_check_2`. Input hashes, which corpus is baseline and which is held-out, and the per-file result of the two unchanged-file checks (the false-positive review).
- `results/custody_events.csv`: `run, seed, event_id, evidence_id, actor, action, timestamp_utc, reason, previous_event_hash, event_hash`. The full custody ledger of each validation run.
