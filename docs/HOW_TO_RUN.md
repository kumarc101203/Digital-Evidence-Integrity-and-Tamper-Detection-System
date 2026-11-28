# How to run B1

Every Windows PowerShell command below was run in a fresh virtual environment (Python 3.11, Windows 10/11) and produced the output shown. The Linux/macOS commands are the direct equivalents (same Python code, POSIX shell syntax); they were not executed on Linux or macOS because no such machine was available for the build.

## 1. Prerequisites

| Need | Detail |
|---|---|
| Python | 3.11 or newer (`requires-python >= 3.11`, because the code uses `tomllib`). Check with `py -3.11 --version` (Windows) or `python3 --version` (Linux/macOS). |
| Git | To clone the repository. |
| Internet | `pip install` downloads `cryptography`, `flask`, `reportlab`, `pytest` (and `tzdata` on Windows). |
| Disk | About 100 MB free for the demo corpus and the validation run. |

## 2. Get the code and create a virtual environment

**Windows PowerShell**

```powershell
git clone https://github.com/kumarc101203/Digital-Evidence-Integrity-and-Tamper-Detection-System.git
cd Digital-Evidence-Integrity-and-Tamper-Detection-System
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell reports that running scripts is disabled, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or skip activation and prefix commands with `.venv\Scripts\` (for example `.venv\Scripts\b1 init`). See [troubleshooting](troubleshooting.md).

**Linux / macOS (bash or zsh)**

```bash
git clone https://github.com/kumarc101203/Digital-Evidence-Integrity-and-Tamper-Detection-System.git
cd Digital-Evidence-Integrity-and-Tamper-Detection-System
python3 -m venv .venv
source .venv/bin/activate
```

The prompt shows `(.venv)` when the environment is active.

## 3. Install

Same on every platform:

```
pip install -e ".[dev,ui]"
```

This installs the package in editable mode and registers the `b1` command. `python -m b1evidence` works as well. Check with `b1 --version`, which prints `b1evidence 0.2.0`.

## 4. Run the tests

```
pytest
```

Expected: `76 passed` in about 15 seconds with `.[dev,ui]` (`73 passed, 1 skipped` with `.[dev]` only; the skipped file is the UI smoke test).

## 5. Generate a demo corpus

```
python scripts/generate_corpus.py --seed 1 --count 20 --out corpus
```

Windows accepts `scripts\generate_corpus.py` too. Expected output: `generated 20 files, 36274479 bytes in corpus`. The files are deterministic for a seed (for example `s1_00_doc.txt` is 2048 bytes). `--count` must be 20 to 50. The `corpus/` directory is git-ignored.

## 6. Create the workspace and signing keys

```
b1 init
b1 keygen
```

`b1 init` prints `initialised workspace`. `b1 keygen` prints the key id and writes `workspace/keys/<key_id>.key.pem` (private), `<key_id>.pub.pem` (public) and `key_id.txt`. It refuses to overwrite an existing key. To encrypt the private key, set a passphrase **before** `keygen` and again in every shell that later signs (`b1 manifest`):

```powershell
$env:B1_KEY_PASSPHRASE = "choose-a-long-passphrase"      # PowerShell
```

```bash
export B1_KEY_PASSPHRASE="choose-a-long-passphrase"       # Linux/macOS
```

Back up and rotate keys as described in [key-management.md](key-management.md). Never commit the `workspace/` directory.

## 7. Register evidence

Windows PowerShell:

```powershell
b1 register --case DEMO --id E01 --file corpus\s1_00_doc.txt --examiner alice --source "benign corpus"
b1 register --case DEMO --id E02 --file corpus\s1_01_log.log --examiner alice
```

Linux/macOS: the same commands with `corpus/s1_00_doc.txt` and `corpus/s1_01_log.log`.

Output: `registered E01 sha256=4484ad58... size=2048`. The source file is untouched; a read-only copy is stored in `workspace/evidence_original_readonly/E01__s1_00_doc.txt`.

## 8. List evidence

```
b1 list
b1 --json list --case DEMO
```

`--json` is a global option and goes **before** the subcommand. The plain output is tab-separated: case, evidence id, size, SHA-256, original name.

## 9. Sign the manifest and verify

Register all evidence first; the manifest covers only items registered when it is signed.

```
b1 manifest --case DEMO --actor alice
b1 verify --case DEMO --actor alice
b1 chain-check --case DEMO
```

Expected from `verify` (exit code 0):

```
MATCH     UNCHANGED  E01
MATCH     UNCHANGED  E02
signature: VALID (ok)
chain: OK
```

`verify` returns exit code 1 if any file, the signature or the custody chain fails (`$LASTEXITCODE` in PowerShell, `$?`/`echo $?` in bash).

## 10. Tamper with a disposable copy and verify again

Automatic, safe by design (it works on a temporary copy and leaves your workspace untouched):

```
b1 tamper-demo --case DEMO --actor alice
```

Expected output:

```
flip_byte  flipped lowest bit of byte 1024                    -> MISMATCH / MODIFIED (detected)
truncate   truncated to 1024 bytes                            -> MISMATCH / TRUNCATED (detected)
rename     renamed to renamed_E01__s1_00_doc.txt              -> NOT FOUND / RENAMED (detected)
replace    replaced with different content of the same size   -> MISMATCH / MODIFIED (detected)
delete     deleted                                            -> NOT FOUND / MISSING (detected)
```

Manual, on your own copy of the workspace (never tamper with the real one):

```powershell
Copy-Item -Recurse workspace workspace_copy
attrib -R workspace_copy\evidence_original_readonly\E01__s1_00_doc.txt
Add-Content workspace_copy\evidence_original_readonly\E01__s1_00_doc.txt "tampered"
b1 --root workspace_copy verify --case DEMO --actor alice
```

```bash
cp -r workspace workspace_copy
chmod u+w workspace_copy/evidence_original_readonly/E01__s1_00_doc.txt
echo tampered >> workspace_copy/evidence_original_readonly/E01__s1_00_doc.txt
b1 --root workspace_copy verify --case DEMO --actor alice
```

Expected (exit code 1):

```
MISMATCH  MODIFIED   E01
MATCH     UNCHANGED  E02
signature: VALID (ok)
chain: OK
```

Running `b1 verify --case DEMO --actor alice` on the real `workspace` still shows `MATCH`. Delete the copy afterwards (`attrib -R` the read-only files first on Windows, or `Remove-Item -Recurse -Force workspace_copy`).

## 11. Export reports

```
b1 export --case DEMO --actor alice --format all
```

Writes `workspace/reports/DEMO_report.csv`, `.json` and `.pdf` after a fresh verification. Use `--format csv`, `json` or `pdf` for one file. The command exits 1 if verification fails.

## 12. Start the API server

Open a second terminal in the repository, activate the venv, and run:

```
b1 serve --port 5000
```

It listens on `http://127.0.0.1:5000` by default and has no authentication unless you set `B1_API_TOKEN` (then add `-H "Authorization: Bearer <token>"`, see [api-reference.md](api-reference.md)). Put a file in the inbox first (the API registers files only from `workspace/inbox/`):

```powershell
Copy-Item corpus\s1_02_data.csv workspace\inbox\
```

```bash
cp corpus/s1_02_data.csv workspace/inbox/
```

PowerShell client calls:

```powershell
$body = @{case_id="DEMO"; evidence_id="E03"; inbox_file="s1_02_data.csv"; examiner="alice"} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/evidence -ContentType "application/json" -Body $body
Invoke-RestMethod "http://127.0.0.1:5000/evidence?case_id=DEMO"
Invoke-RestMethod http://127.0.0.1:5000/verify/DEMO
Invoke-RestMethod "http://127.0.0.1:5000/export/DEMO?format=json"
Invoke-RestMethod http://127.0.0.1:5000/chain
```

curl (Linux/macOS, or `curl.exe` on Windows for the GET calls):

```bash
curl -s -X POST http://127.0.0.1:5000/evidence -H "Content-Type: application/json" \
  -d '{"case_id":"DEMO","evidence_id":"E03","inbox_file":"s1_02_data.csv","examiner":"alice"}'
curl -s "http://127.0.0.1:5000/evidence?case_id=DEMO"
curl -s http://127.0.0.1:5000/verify/DEMO
curl -s "http://127.0.0.1:5000/export/DEMO?format=json"
curl -s http://127.0.0.1:5000/chain
```

The POST returns status 201 and the evidence object. A new item is not covered by the existing manifest until you run `b1 manifest --case DEMO --actor alice` again. A path such as `..\x` in `inbox_file` returns 400 with `{"error": "inbox_file must be a file name inside the inbox directory"}`. Stop the server with Ctrl+C. Details: [api-reference.md](api-reference.md).

## 12b. Optional: the Streamlit UI

Install the extra once, then launch it (in a second terminal, venv active):

```powershell
pip install -e ".[ui]"
b1 ui                        # http://127.0.0.1:8501, same workspace as the CLI
b1 --root D:\cases\ws ui      # another workspace
b1 ui --port 8600
```

Open http://127.0.0.1:8501 in a browser. Equivalent without the `b1` wrapper: `streamlit run src/b1evidence/ui/app.py --server.address 127.0.0.1`. Stop with Ctrl+C. Pages and screenshots: [ui.md](ui.md).

## 13. Run the full validation

```
python scripts/validate.py
```

It builds two generated corpora (seeds 1 and 2, 30 files each), applies 5 tamper scenarios to every file on disposable copies, and rewrites `results/metrics.json`, `results/metrics.md`, `results/tamper_results.csv`, `results/split_manifest.csv` and `results/custody_events.csv`. It ends with `RESULT: PASS` and exit code 0 when detection is 100% and there are no false mismatches. Hash throughput and timing numbers vary by machine. If you only want to try the tool, run `git checkout results/` afterwards to restore the committed numbers.

## 14. Clean up

```powershell
deactivate
attrib -R workspace\evidence_original_readonly\* /S
Remove-Item -Recurse -Force workspace, corpus
```

```bash
deactivate
chmod -R u+w workspace && rm -rf workspace corpus
```

## Quick reference

| Goal | Command |
|---|---|
| Version | `b1 --version` |
| All commands | `b1 --help`, `b1 <command> --help` |
| Different workspace | `b1 --root <dir> <command>` |
| Exit codes | 0 ok, 1 verification problem, 2 usage or input error |
| Visual UI | `pip install -e ".[ui]"` then `b1 ui` |

Full option list: [usage-cli.md](usage-cli.md). Problems: [troubleshooting.md](troubleshooting.md).

## New in 0.2.0: integrity, access and operations

After a case is signed (section above), these commands work on the same workspace:

```powershell
b1 export --case DEMO --actor alice --format json --sign
b1 verify-report --file workspace\reports\DEMO_report.json      # report signature: VALID (ok)
b1 merkle-proof --event-id 1 --case DEMO                          # prints root, proof and "verified": true
b1 hash corpus\s1_00_doc.txt --expect-sha256 <hex>                # exit 1 on MISMATCH
b1 audit --all --actor alice                                      # PASS or FAIL, writes reports\audit_<utc>.json
b1 backup --dest D:\b1-backup                                     # database, manifests, public keys; no private keys, no originals
b1 rotate-key --actor alice                                       # old key moves to keys\retired, old manifests still verify
b1 keys
```

RBAC lab: `b1 user add --name root --role admin`, then `$env:B1_ACTOR = "root"`, add a `reviewer`, and see `b1 register` refused for that user (exit 2). Remove `workspace\users.json` to switch RBAC off again.

API with a token: `$env:B1_API_TOKEN = "<random>"; b1 serve`, then `Invoke-RestMethod http://127.0.0.1:5000/whoami -Headers @{Authorization = "Bearer <random>"}`.

Optional RFC 3161 timestamp: `b1 manifest --case DEMO --actor alice --timestamp-url <TSA URL>`, then `b1 verify-timestamp --case DEMO`. This needs a reachable TSA; none was contacted while writing this guide, the code is tested against a mock TSA.
