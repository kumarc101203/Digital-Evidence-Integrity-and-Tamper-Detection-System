# CLI reference

Entry points: `b1` (console script) and `python -m b1evidence`. Global options go **before** the subcommand.

| Option | Meaning |
|---|---|
| `--root PATH` | Workspace root (default `workspace`, from `configs/b1.toml`). |
| `--json` | JSON output for `list` and `verify`. |
| `--version` | Print the version. |

Exit codes: `0` success; `1` verification problem (mismatch, not found, invalid signature or broken chain); `2` usage or input error.

| Command | Purpose | Required options |
|---|---|---|
| `b1 init` | Create directories and database. | none |
| `b1 keygen` | Generate an Ed25519 key pair in `<root>/keys`. Refuses to overwrite. Set `B1_KEY_PASSPHRASE` first to encrypt the private key. | none |
| `b1 register` | Register a file as evidence. | `--case --id --file --examiner`; optional `--source --timezone --notes` |
| `b1 list` | List evidence. | optional `--case` |
| `b1 copy` | Make a writable working copy. | `--id --actor` |
| `b1 manifest` | Build and sign the case manifest (adds `merkle_root`). With a TSA URL it also writes `manifests/<case>.manifest.tsr`. | `--case --actor`; optional `--timestamp-url` |
| `b1 verify` | Verify originals against the signed manifest; also checks the Merkle root when the manifest has one. | `--case --actor`; optional `--reason --public-key --no-record` |
| `b1 chain-check` | Validate the custody chain. With `--case`, also compare with the signed chain head. | optional `--case` |
| `b1 export` | Verify, then write reports. | `--case --actor`; optional `--format csv|json|pdf|all --public-key --sign` |
| `b1 tamper-demo` | Apply the five tamper scenarios, one at a time, to a disposable copy of the first evidence item and verify. The real root is untouched. | `--case --actor` |
| `b1 verify-timestamp` | Check the RFC 3161 token of a case: granted status and that it holds the manifest digest. | `--case` |
| `b1 verify-report` | Check a detached `.sig` of an exported report. | `--file`; optional `--public-key` |
| `b1 keys` | List active, retired and public key ids (JSON). | none |
| `b1 rotate-key` | Retire the active private key to `keys/retired/`, create a new pair, append `KEY_ROTATE`. | `--actor` |
| `b1 hash` | Streamed SHA-256, SHA-512 and size of any file, no registration. | `FILE`; optional `--expect-sha256 --progress` |
| `b1 merkle-proof` | Print and check a Merkle inclusion proof for one custody event. | `--event-id`; optional `--case` |
| `b1 user add` / `list` / `remove` | Manage `<root>/users.json` (RBAC). | `add`: `--name --role`, optional `--token`; `remove`: `--name` |
| `b1 backup` | Copy the database (SQLite online backup), manifests, public keys and `key_id.txt` to a new or empty folder with `backup_manifest.json`. | `--dest` |
| `b1 restore` | Restore a backup into a root that has no `custody.db`; checks file hashes and the chain. | `--src` |
| `b1 audit` | Verify every signed case (or one) and write `reports/audit_<utc>.json`. | `--actor`; optional `--case --all --no-record --out` |
| `b1 serve` | Run the Flask API (default `127.0.0.1:5000`). A non-loopback `--host` needs `B1_API_TOKEN`, else exit 2. | optional `--port --host` |
| `b1 ui` | Launch the optional Streamlit UI on `127.0.0.1` (default port 8501), headless; uses `--root` as the default workspace. Needs `pip install -e ".[ui]"`; exits 2 with an install hint otherwise. See [ui.md](ui.md). | optional `--port` |

## Option details and defaults

Checked against `b1 <command> --help`.

| Command | Option | Default | Notes |
|---|---|---|---|
| `register` | `--source` | empty, stored as `unspecified` | Where the item came from. |
| `register` | `--timezone` | `UTC` | `UTC` or an IANA name (`Asia/Kolkata`). |
| `register` | `--notes` | empty | Free text. |
| `register` | `--id` | none | `evidence_id`, unique across all cases. |
| `list` | `--case` | all cases | Plain output is tab-separated: case, id, bytes, SHA-256, original name. |
| `verify` | `--reason` | `scheduled verification` | Stored in the custody event. |
| `verify`, `export` | `--public-key` | `<root>/keys/<key_id>.pub.pem` | Use it to check an old manifest after key rotation. |
| `export` | `--format` | `all` | `csv`, `json`, `pdf` or `all`. |
| `serve` | `--port` | `5000` | |
| `serve` | `--host` | `127.0.0.1` | Any other address requires `B1_API_TOKEN`. |
| `manifest` | `--timestamp-url` | env `B1_TSA_URL`, else off | RFC 3161 TSA endpoint. |
| `verify`, `audit` | `--no-record` | records `VERIFY` events | Leaves the ledger unchanged. |
| `audit` | `--out` | `<root>/reports` | Directory for `audit_<utc>.json`. |
| `audit` | `--case` / `--all` | every manifest | Exit 2 when there is no manifest. |
| `export` | `--sign` | off | Writes `<file>.sig` next to every exported file, signed with the active key. |
| `hash` | `--expect-sha256` | none | Exit 1 on a difference. `--progress` prints to stderr. |
| `merkle-proof` | `--case` | whole ledger | With `--case`, uses the root and size signed in that manifest. |

Ids (`--case`, `--id`) must match `[A-Za-z0-9_.-]{1,64}`. Environment variable: `B1_KEY_PASSPHRASE` encrypts the private key at `keygen` and decrypts it at `manifest`. `--root` and `--json` are accepted only **before** the subcommand (`b1 --json list`, not `b1 list --json`). `verify`, `export` and `chain-check` exit with 1 on a detected problem; `tamper-demo` exits 1 only if a scenario goes undetected. `register`, `copy`, `manifest`, `verify`, `export`, `audit` (unless `--no-record`), `rotate-key` (`KEY_ROTATE`) and `manifest --timestamp-url` (`TIMESTAMP`) append custody events; `init`, `keygen`, `list`, `chain-check`, `keys`, `hash`, `merkle-proof`, `verify-timestamp`, `verify-report`, `backup`, `restore`, `user`, `tamper-demo` and `serve` do not. `verify-report`, `hash --expect-sha256` and `audit` exit 1 on a failed check.

Example `tamper-demo` and `export` output are in [HOW_TO_RUN.md](HOW_TO_RUN.md).

## Access control on the CLI (RBAC)

RBAC is off until `<root>/users.json` exists. The first `b1 user add` must use `--role admin` and turns RBAC on. From then on every command except `init`, `serve` and `ui` needs an actor that is a listed user and whose role grants the command. The actor is the `--actor` (or `--examiner` for `register`) value, else the environment variable `B1_ACTOR`. Roles and permissions:

| Role | Commands allowed |
|---|---|
| `examiner` | `register`, `copy`, `manifest`, `verify`, `export`, `tamper-demo`, `hash`, `list`, `chain-check`, plus read-only `verify-timestamp`, `verify-report`, `merkle-proof` |
| `reviewer` | `list`, `verify`, `export`, `chain-check`, `merkle-proof`, `audit`, `verify-timestamp`, `verify-report` (no `register`, no `manifest`) |
| `admin` | everything, including `keygen`, `rotate-key`, `keys`, `backup`, `restore`, `user` |

A denied command prints `error: access denied: ...` and exits 2. The CLI actor is typed text, so this authorises a declared name and does not authenticate a person; see [limitations.md](limitations.md). Real binding comes from API tokens mapped to users in `users.json` ([api-reference.md](api-reference.md)). The last admin cannot be removed or demoted.

```powershell
b1 user add --name root --role admin
$env:B1_ACTOR = "root"
b1 user add --name bob --role reviewer --token "<long random token>"   # only the SHA-256 of the token is stored
b1 user list
```

## Worked example

```powershell
python scripts\generate_corpus.py --seed 1 --count 20 --out corpus
b1 init
b1 keygen
b1 register --case DEMO --id E01 --file corpus\s1_00_doc.txt --examiner alice --source "benign corpus"
b1 manifest --case DEMO --actor alice
b1 verify --case DEMO --actor alice
```

Example output of `verify`:

```
MATCH     UNCHANGED  E01
signature: VALID (ok)
chain: OK
```

After modifying the stored file (clear the read-only attribute first), the line becomes `MISMATCH  MODIFIED   E01`. A renamed file prints `NOT FOUND  RENAMED  E01 -> <new name>`.

Register any new evidence **before** `b1 manifest`; the manifest covers only items registered at signing time. Re-run `b1 manifest` after adding items (it overwrites that case's manifest file).

## 0.2.0 command examples

```powershell
b1 manifest --case DEMO --actor alice --timestamp-url https://tsa.example/tsr   # or set B1_TSA_URL
b1 verify-timestamp --case DEMO
b1 export --case DEMO --actor alice --format all --sign
b1 verify-report --file workspace\reports\DEMO_report.pdf
b1 merkle-proof --event-id 3 --case DEMO
b1 hash D:\images\disk.dd --expect-sha256 <hex> --progress
b1 keys
b1 rotate-key --actor alice
b1 audit --all --actor scheduled-audit --out D:\audits
b1 backup --dest D:\b1-backup
b1 --root D:\b1-restored restore --src D:\b1-backup
```

Scheduled audit examples are in `scripts/schedule/` (`b1-audit.ps1`, `b1-audit-task.xml` for Task Scheduler, `b1-audit.cron`). The XML was written but not run through `schtasks` in this environment.

`verify-timestamp` checks that the token reports status granted and contains the SHA-256 of the canonical manifest. It does **not** validate the CMS signature or the TSA certificate chain; use `openssl ts -verify` for that.

## Output files

`workspace/evidence_original_readonly/`, `working_copies/`, `manifests/<case>.manifest.json` (and `.tsr`), `reports/<case>_report.{csv,json,pdf}` (and `.sig`), `reports/audit_<utc>.json`, `keys/` (and `keys/retired/`), `users.json`, `custody.db`.
