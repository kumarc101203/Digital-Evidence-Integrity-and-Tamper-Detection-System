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
| `action` | TEXT | `REGISTER`, `WORKING_COPY`, `SIGN_MANIFEST`, `VERIFY`, `EXPORT`, and since 0.2.0 `TIMESTAMP` (case id; reason names the `.tsr` and provider) and `KEY_ROTATE` (`evidence_id` is `system`; reason holds old and new key id). |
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
| `manifest.merkle_root` | Hex SHA-256 Merkle root over events 1..`merkle_leaf_count` (0.2.0). Absent in older manifests; the verifier then skips the Merkle check. |
| `manifest.merkle_leaf_count` | Number of events in that tree (0.2.0). |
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
| `merkle.ok`, `merkle.reason` | Merkle root check (0.2.0); passes when the manifest has no root. |
| `ok` | Signature valid, chain valid, Merkle check passed and all files `MATCH`. |

## Report files (`workspace/reports/<case_id>_report.*`)

- CSV: `case_id, evidence_id, original_name, stored_name, byte_size, media_type, sha256, sha512, acquisition_utc, timezone, examiner, source, notes, verify_status, verify_detail`.
- JSON: `case_id, generated_utc, tool_version, signature, chain, evidence[], verification[], custody_events[], limitations[]`.
- PDF: same content, with tables and the limitations text.

## Result files

- `results/metrics.json` and `results/metrics.md`: validation metrics (see [test report](test-and-validation-report.md)).
- `results/tamper_results.csv`: `run, seed, evidence_id, scenario, action, expected_detail, status, detail, detected_as_expected` (`expected_detail` is the scenario truth).
- `results/split_manifest.csv`: `run, seed, role, evidence_id, name, size, sha256, unchanged_check_1, unchanged_check_2`. Input hashes, which corpus is baseline and which is held-out, and the per-file result of the two unchanged-file checks (the false-positive review).
- `results/custody_events.csv`: `run, seed, event_id, evidence_id, actor, action, timestamp_utc, reason, previous_event_hash, event_hash`. The full custody ledger of each validation run.

## Files added in 0.2.0

- **`<root>/users.json`**: `{"<name>": {"role": "examiner|reviewer|admin", "token_sha256": "<hex, optional>"}}`. Written atomically. Presence turns RBAC on. Only the token's SHA-256 is stored.
- **`reports/<file>.sig`** (detached report signature, JSON): `file`, `sha256` (of the report bytes), `key_id`, `algorithm` (`Ed25519`), `signature_b64` (over the file bytes).
- **API `report_signature`** (`/export/<case>?sign=1`): signature over the canonical JSON of the report without that field.
- **`manifests/<case>.manifest.tsr`**: the RFC 3161 TimeStampResp returned by the TSA for the SHA-256 of the canonical manifest.
- **`reports/audit_<utc>.json`**: `generated_utc`, `tool_version`, `actor`, `ok`, `cases[]` with `case_id`, `ok`, `signature`, `chain`, `merkle`, `results` (or `error` when a case could not be verified).
- **`backup_manifest.json`** (inside a backup folder): `created_utc`, `files` (SHA-256 of every backed-up file), `note` (originals are not included).
- **`keys/retired/<key_id>.key.pem`**: private keys retired by `b1 rotate-key`. Never used for signing.
- **Merkle proof output** (`b1 merkle-proof`): `event_id`, `leaf_event_hash`, `index`, `tree_size`, `root`, `proof[]`, `verified`.
