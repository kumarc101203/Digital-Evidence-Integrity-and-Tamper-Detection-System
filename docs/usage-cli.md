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
