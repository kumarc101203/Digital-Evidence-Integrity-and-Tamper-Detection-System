# Troubleshooting and FAQ

## Windows and PowerShell

| Symptom | Cause and fix |
|---|---|
| `.venv\Scripts\Activate.ps1 cannot be loaded because running scripts is disabled on this system` | PowerShell execution policy. Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once (no administrator rights needed), or run for one session only: `Set-ExecutionPolicy -Scope Process Bypass`. Or skip activation and call `.venv\Scripts\python` and `.venv\Scripts\b1` directly. |
| `py` is not recognised | Install Python 3.11+ from python.org with the "py launcher" option, or use `python -m venv .venv` if `python --version` shows 3.11 or newer. |
| `b1` is not recognised | The venv is not active (prompt lacks `(.venv)`), or the install step was skipped. Activate, then `pip install -e ".[dev,ui]"`. Fallback: `python -m b1evidence <command>`. |
| `PermissionError` or "Access is denied" when deleting `workspace\evidence_original_readonly\...` | Originals carry the read-only attribute on purpose. Clear it first: `attrib -R workspace\evidence_original_readonly\* /S`, or `Remove-Item -Recurse -Force workspace`. |
| Appending to an original fails with "Access to the path is denied" | Same attribute. For a deliberate test on a **copy**: `attrib -R <file>`. Never do this on the real workspace. |
| `venv` creation fails with `Permission denied` on `python.exe` | Antivirus or an indexer locks the file. Delete `.venv` and retry. If `pip` is missing: `.venv\Scripts\python -m ensurepip --upgrade`. |
| `error: invalid timezone: 'X'` | Use an IANA name such as `Asia/Kolkata`, or `UTC`. On Windows the `tzdata` package is installed by `pip install -e .`. |
| JSON body for `curl.exe` fails with a parse error | PowerShell strips double quotes when passing arguments to native programs. Use `Invoke-RestMethod` with `ConvertTo-Json` (see [HOW_TO_RUN.md](HOW_TO_RUN.md)). |
| Long paths or OneDrive folders cause odd copy errors | Clone to a short local path such as `C:\src\b1`. |

## Linux and macOS

| Symptom | Fix |
|---|---|
| `python3: command not found` or version below 3.11 | Install Python 3.11+ (`apt install python3.11 python3.11-venv`, `brew install python@3.11`) and create the venv with that interpreter. |
| `ensurepip is not available` | `apt install python3-venv`. |
| `Permission denied` deleting or editing an original | Originals are mode `0400`. Use `chmod u+w <file>` on a copy; `chmod -R u+w workspace` before `rm -rf workspace`. |

## B1 errors

| Message | Meaning and fix |
|---|---|
| `error: a private key already exists in the keys directory; refusing to overwrite` | `b1 keygen` never overwrites. Use `--root` for a new workspace, or follow rotation in [key-management.md](key-management.md). |
| `error: no private key found; run 'b1 keygen' first` | No `*.key.pem` under `<root>/keys`. Check `--root`. |
| `error: cannot load private key (passphrase wrong or missing ...)` | Set `B1_KEY_PASSPHRASE` to the value used at `keygen` in this shell. |
| `error: cannot read manifest ...DEMO.manifest.json` | `b1 manifest --case DEMO --actor <name>` has not been run, or `--root` differs. |
| `error: no evidence registered for case ...` | Register evidence first. |
| `error: evidence_id already registered: E01` | Ids are unique across all cases. Pick another id. |
| `error: invalid case_id` or `invalid evidence_id` | Ids must match `[A-Za-z0-9_.-]{1,64}`. |
| `b1: error: unrecognized arguments: --json` | `--json` and `--root` are global options and go before the subcommand: `b1 --json list`. |
| `MISMATCH` or `NOT FOUND` after you changed a file | Working as intended; B1 reports and never repairs. Compare with `b1 --json verify ...` and the original source. |
| New evidence is missing from `verify` | The manifest covers only items registered at signing time. Run `b1 manifest` again. |
| `signature: INVALID (signature does not match manifest content)` | The manifest file was edited, or you passed the wrong public key. |
| `chain: BROKEN at event N` | The database was edited or replaced, or events after the signed head were removed. Restore `custody.db` from backup. |
| Port 5000 already in use | `b1 serve --port 5001`. |
| HTTP 400 `inbox_file must be a file name inside the inbox directory` | Copy the file into `<root>/inbox/` and send only its name. |

## FAQ

**Does B1 change my source file?** No. Registration reads it and copies it. The source stays as it was.

**Why does `b1 verify` write to the database?** Each verification appends `VERIFY` events to the custody chain. `tamper-demo` does not (it uses `record=False` on a temporary copy).

**Can I use my own evidence files?** Yes: `b1 register --case C1 --id E1 --file <path> --examiner <name>`. Keep real evidence and `workspace/` out of git.

**Is it safe to expose the API?** Not as shipped. By default it binds to `127.0.0.1` with no authentication. If you set `B1_API_TOKEN` you can bind another address, but put TLS in front of it because the token travels in a header.

**Where are the PDF and CSV reports?** `workspace/reports/` after `b1 export`.

**Why is the manifest signed by one key only?** See [key-management.md](key-management.md) and [limitations.md](limitations.md).

**Is this court-ready?** No. It is a prototype for learning; see [limitations.md](limitations.md), item 10.

## 0.2.0 errors

| Message or symptom | Cause and fix |
|---|---|
| `error: access denied: unknown actor ... (RBAC is on; ...)` | `<root>/users.json` exists. Pass `--actor <listed user>` or set `B1_ACTOR`. Delete `users.json` only if you really want RBAC off. |
| `error: access denied: role 'reviewer' may not use 'register'` | The role lacks that permission; see the table in [usage-cli.md](usage-cli.md). |
| `error: the first user must have role admin` | `b1 user add` on a root without `users.json` needs `--role admin`. |
| `cannot read .../users.json` | The file is malformed. B1 fails closed instead of turning RBAC off; fix or restore the file. |
| API returns `401 {"error": "unauthorized"}` | `B1_API_TOKEN` or a user token is configured. Send `Authorization: Bearer <token>`. |
| API returns 403 on `/audit/<case>` | The default API role `examiner` has no `audit` permission. Set `B1_API_ROLE=admin` or `reviewer`, or use a user token. |
| `b1 serve --host 0.0.0.0` exits 2 | A non-loopback address needs `B1_API_TOKEN`. |
| `refusing to restore: ... custody.db already exists` | `b1 restore` only fills a root with no database. Use a new `--root`. |
| Backup destination refused | `--dest` must be new or empty. |
| `b1 audit` exits 2 with `no manifests to audit` | Sign a case first (`b1 manifest`). |
| `merkle: FAIL` in `b1 verify` | The signed Merkle root does not match the ledger. Treat it like a chain failure and compare with a backup. |
| `verify-timestamp` fails | No `.tsr` for that case, the status is not granted, or the token lacks the manifest digest. Re-run `manifest --timestamp-url` after the manifest changes. |
| Old manifest fails after `rotate-key` | Keep `keys/<old_id>.pub.pem`; or pass it with `--public-key`. Rotation keeps old public keys. |
