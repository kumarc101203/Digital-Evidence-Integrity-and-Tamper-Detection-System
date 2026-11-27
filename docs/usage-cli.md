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
| `b1 manifest` | Build and sign the case manifest. | `--case --actor` |
| `b1 verify` | Verify originals against the signed manifest. | `--case --actor`; optional `--reason --public-key` |
| `b1 chain-check` | Validate the custody chain. With `--case`, also compare with the signed chain head. | optional `--case` |
| `b1 export` | Verify, then write reports. | `--case --actor`; optional `--format csv|json|pdf|all --public-key` |
| `b1 tamper-demo` | Apply the five tamper scenarios, one at a time, to a disposable copy of the first evidence item and verify. The real root is untouched. | `--case --actor` |
| `b1 serve` | Run the Flask API on `127.0.0.1` (default port 5000). | optional `--port` |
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
| `serve` | `--port` | `5000` | Always binds `127.0.0.1`. |

Ids (`--case`, `--id`) must match `[A-Za-z0-9_.-]{1,64}`. Environment variable: `B1_KEY_PASSPHRASE` encrypts the private key at `keygen` and decrypts it at `manifest`. `--root` and `--json` are accepted only **before** the subcommand (`b1 --json list`, not `b1 list --json`). `verify`, `export` and `chain-check` exit with 1 on a detected problem; `tamper-demo` exits 1 only if a scenario goes undetected. `register`, `copy`, `manifest`, `verify` and `export` append custody events; `init`, `keygen`, `list`, `chain-check`, `tamper-demo` and `serve` do not.

Example `tamper-demo` and `export` output are in [HOW_TO_RUN.md](HOW_TO_RUN.md).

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

## Output files

`workspace/evidence_original_readonly/`, `working_copies/`, `manifests/<case>.manifest.json`, `reports/<case>_report.{csv,json,pdf}`, `keys/`, `custody.db`.
