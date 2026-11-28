# Module reference

Every package under `src/b1evidence/`, with its public functions. Signatures are copied from the code. All functions that touch evidence take a workspace `root` (default `workspace`).

Dependency direction: `cli`/`api` -> `verify`, `report`, `manifest`, `ingest`, `tamper` -> `custody` -> `config`.

## Top level

| Module | Purpose |
|---|---|
| `__init__.py` | Defines `__version__` (`0.2.0`). |
| `__main__.py` | `python -m b1evidence` calls `cli.main`. |
| `config.py` | Shared constants, paths and validation. |
| `cli.py` | argparse CLI; see [usage-cli.md](usage-cli.md). |

`config.py`:

| Item | Description |
|---|---|
| `ID_RE` | `^[A-Za-z0-9_.-]{1,64}$`, the only accepted form for case and evidence ids. |
| `CHUNK_SIZE` | 1 MiB (`1 << 20`), the streaming read size. |
| `ZERO_HASH` | 64 zeros, the `previous_event_hash` of the first event. |
| `B1Error` | Expected, user-facing error. The CLI prints `error: ...` and exits 2; the API returns 400. |
| `load_config()` | Defaults merged with the `[b1]` table of `configs/b1.toml` (read from the current directory). |
| `Paths(root)` | Attributes `originals`, `working`, `manifests`, `reports`, `keys`, `inbox`, `db`; `ensure()` creates the directories. |
| `check_id(value, label)` | Validates an id against `ID_RE`. |
| `check_timezone(name)` | Accepts `UTC` or an IANA name known to `zoneinfo`. |

## `ingest/` (acquire and register)

| Item | Description |
|---|---|
| `hashing.stream_hash(path, chunk_size=CHUNK_SIZE) -> (size, sha256, sha512)` | Reads in binary mode in 1 MiB chunks and updates both digests in one pass. |
| `models.Evidence` | Dataclass with the 13 evidence fields; `to_dict()`. `EVIDENCE_FIELDS` lists the names in order. |
| `registry.register(root, case_id, evidence_id, source_path, examiner, source="", timezone="UTC", notes="")` | Hashes the source, copies it to `evidence_original_readonly/<evidence_id>__<name>`, re-hashes the copy (deletes it on any difference), sets it read-only, inserts the row and appends `REGISTER`. Empty `source` is stored as `unspecified`. Never modifies the source. |
| `registry.get_evidence(conn, evidence_id)` | One row as a dict, or `B1Error`. |
| `registry.list_evidence(root, case_id=None)` | All rows, optionally for one case. |
| `registry.make_working_copy(root, evidence_id, actor)` | Writable copy in `working_copies/`; appends `WORKING_COPY`. |

## `custody/` (database and ledger)

| Item | Description |
|---|---|
| `db.SCHEMA`, `db.connect(db_path)` | Creates tables `evidence` and `custody_event` and the two triggers that abort `UPDATE` and `DELETE` on `custody_event`. Returns a connection with `sqlite3.Row` rows and explicit transactions. |
| `ledger.utc_now()` | UTC timestamp with microseconds and `Z`. |
| `ledger.compute_event_hash(event)` | SHA-256 over `event_id`, `evidence_id`, `actor`, `action`, `timestamp_utc`, `reason`, `previous_event_hash`. |
| `ledger.append_event(conn, evidence_id, actor, action, reason, timestamp_utc=None)` | Appends one event inside `BEGIN IMMEDIATE`, chained to the previous event hash. |
| `ledger.list_events(conn)` | All events ordered by id. |
| `ledger.chain_state(conn)` | `(event_count, head_hash)`. |
| `ledger.validate_chain(conn, expected_head=None)` | Returns `(ok, first_bad_event_id, reason)`. With `expected_head=(count, hash)` it also detects removal of events up to the signed head. |

Actions in use: `REGISTER`, `WORKING_COPY`, `SIGN_MANIFEST`, `VERIFY`, `EXPORT` (see [data-dictionary.md](data-dictionary.md)).

## `manifest/` (sign)

| Item | Description |
|---|---|
| `canonical.canonical_bytes(obj)` | JSON with sorted keys, compact separators, UTF-8. This is the signed byte string. |
| `keys.generate_keypair(keys_dir) -> key_id` | See [key-management.md](key-management.md). |
| `keys.load_private(keys_dir, key_id=None)`, `keys.load_public(path)`, `keys.key_id_of(public_key)` | Key loading; `PASSPHRASE_ENV = "B1_KEY_PASSPHRASE"`. |
| `signing.build_manifest(conn, case_id, key_id)` | Case evidence rows, chain head and event count; `B1Error` if the case has no evidence. |
| `signing.sign(manifest, private_key)` | Envelope with `manifest`, `signature_b64`, `key_id`, `algorithm`. |
| `signing.verify_envelope(envelope, public_key) -> (valid, reason)` | Never raises on malformed input. |
| `signing.write_envelope`, `signing.read_envelope` | JSON file I/O. |
| `signing.issue_manifest(root, case_id, actor)` | Older alternative that logs `MANIFEST_SIGN`. Not used by the CLI or API; `service.create_manifest` is the live path. Kept to avoid an unrequested code change. |
| `service.create_manifest(root, case_id, actor, key_id=None) -> (path, envelope)` | Builds and signs with the chain head captured before the `SIGN_MANIFEST` event, writes `manifests/<case>.manifest.json`. |

## `verify/`

`verifier.verify_case(root, case_id, actor, reason="scheduled verification", public_key_path=None, evidence_ids=None, record=True)` checks the envelope signature, validates the custody chain against the signed head, and classifies every evidence file:

| Status | Detail | Rule |
|---|---|---|
| `MATCH` | `UNCHANGED` | Size, SHA-256 and SHA-512 equal the recorded values. |
| `MISMATCH` | `MODIFIED` | File present, bytes differ, not shorter. |
| `MISMATCH` | `TRUNCATED` | File present and shorter than recorded. |
| `NOT FOUND` | `RENAMED` | Name absent, another file in the directory has the recorded size and SHA-256 (`renamed_to`). |
| `NOT FOUND` | `MISSING` | Name absent and no such file. |

It returns `case_id`, `signature`, `chain`, `results`, `all_match` and `ok`, and appends one `VERIFY` event per item unless `record=False`. It never modifies or repairs evidence. `manifest_path(root, case_id)` returns the manifest location.

## `report/`

| Item | Description |
|---|---|
| `exporters.build_report(root, case_id, verification)` | Report dict: case id, generation time, tool version, signature, chain, evidence rows, verification results, the custody events whose `evidence_id` is one of the case's evidence ids (so `SIGN_MANIFEST` and `EXPORT` events, which carry the case id, are not listed) and the `LIMITATIONS` text. |
| `exporters.export_json`, `export_csv` | CSV columns are in `CSV_FIELDS` (evidence fields plus `verify_status`, `verify_detail`). |
| `exporters.export_all(root, case_id, verification, fmt, actor)` | Writes `csv`, `json`, `pdf` or `all` to `reports/`, appends `EXPORT`, returns the paths. |
| `pdf.export_pdf(report, path)` | reportlab PDF. |

## `tamper/`

Only runs on a disposable copy (a directory containing the marker file `.b1_disposable`); every function refuses the real workspace.

| Item | Description |
|---|---|
| `SCENARIOS`, `EXPECTED_DETAIL`, `APPLY` | The five scenarios, the detail each must produce, and the dispatch table. |
| `make_disposable(root, dest)` | Copies the workspace without private keys and writes the marker. |
| `flip_byte`, `truncate`, `rename`, `replace`, `delete` | Flip the lowest bit of the middle byte; truncate to half; rename with a `renamed_` prefix; overwrite with inverted bytes of equal size; delete. Each returns a description. |
| `restore(disposable_root, pristine_root, stored_name)` | Copy one original back from the pristine root and remove a renamed leftover, between scenarios. |

## `api/`

`app.create_app(root)` returns the Flask app; `app.run(root, port=5000)` serves it on `127.0.0.1`. Routes are listed in [api-reference.md](api-reference.md). The acting user recorded for API verifications is the constant `api`.

## `ui/`  (optional)

`app.py` is the Streamlit front end. Each page calls the functions above (`registry`, `create_manifest`, `verify_case`, `list_events`/`validate_chain`, `tamper.scenarios.run_demo`, `export_all`); it holds no integrity logic of its own. `tamper.scenarios.run_demo(root, case_id, actor)` is shared by `b1 tamper-demo` and the UI. See [ui.md](ui.md).

## Scripts

| Script | Purpose |
|---|---|
| `scripts/generate_corpus.py` | `generate(out, seed, count)`; CLI `--seed` (default 1), `--count` (default 30), `--out` (default `corpus`). See [test-corpus.md](test-corpus.md). |
| `scripts/validate.py` | Full validation; see [test-and-validation-report.md](test-and-validation-report.md). |
| `scripts/make_sample.py` | Rebuilds `samples/` with a throwaway key. |
| `scripts/ui_screenshots.py` | Maintainer helper: captures `docs/screenshots/*.png` from a running UI with Playwright (not a project dependency). |

## Added in 0.2.0

| Module | Public items |
|---|---|
| `rbac.py` | `ROLES`, `PERMISSIONS`, `load_users`, `enabled`, `require(root, actor, permission)`, `add_user`, `remove_user`, `list_users`, `user_for_token`, `hash_token`, `Forbidden` (a `B1Error`). |
| `custody/merkle.py` | Root over event hashes, inclusion proof, `verify_proof`. Leaf = SHA-256(0x00 + event hash bytes), node = SHA-256(0x01 + left + right). |
| `manifest/timestamp.py` | `TimestampProvider` protocol, `Rfc3161Provider(url)`, a mock provider, `verify_timestamp`. No new dependency. |
| `manifest/keys.py` | `rotate_keypair(keys_dir)`, `list_keys(keys_dir)`. |
| `manifest/service.py` | `create_manifest(..., timestamper=None)`. |
| `manifest/signing.py` | `build_manifest` adds `merkle_root` and `merkle_leaf_count`. |
| `verify/verifier.py` | `verify_case` result gains `merkle: {ok, reason}`; `record=False` is exposed as `--no-record`. |
| `report/exporters.py` | `sign_file`, `verify_file_signature`; `export_all(..., sign=False)`. |
| `ingest/hashing.py` | `stream_hash(path, chunk_size, progress=None)`. |
| `ops/backup.py` | `backup(root, dest)`, `restore(root, src)`; `backup_manifest.json`. |
| `ops/audit.py` | `audit(root, cases, actor, record=True, out=None)` returns `(ok, report, path)`. |
| `api/app.py` | `create_app(root)` with auth, RBAC, `/whoami`, `/audit/<case>`, `sign=1`; `run(root, port, host)`. |
| `ui/app.py` | `Operations` page. |
Scripts: `scripts/check_docs.py` (docs link and command checker), `scripts/make_architecture_png.py`, `scripts/schedule/*`.
