# How to use B1 in practice

B1 answers one question: **are these files byte-for-byte what was recorded when they were registered, and has the record itself been left alone?** Every workflow below is built on that.

Commands marked "run" were executed in a clean Windows virtual environment while writing this page. Commands marked "not run" are given as written but were not executed (they change the machine, such as creating a scheduled task). Replace `alice`, `CASE1` and paths with your own. Install and basics: [HOW_TO_RUN.md](HOW_TO_RUN.md). All commands: [usage-cli.md](usage-cli.md).

All examples assume the virtual environment is active (`.venv\Scripts\Activate.ps1`) so `b1` is on the path. Global options (`--root`, `--json`) go before the subcommand.

## 1. Student forensic lab: evidence intake

Goal: register lab files so any later change is provable.

```powershell
b1 init
$env:B1_KEY_PASSPHRASE = "a long passphrase"     # optional, encrypts the private key
b1 keygen
b1 register --case LAB01 --id E01 --file D:\evidence\notes.txt --examiner alice --source "lab handout"
b1 register --case LAB01 --id E02 --file D:\evidence\capture.log --examiner alice
b1 manifest --case LAB01 --actor alice           # signs the case; do this after every batch
b1 verify   --case LAB01 --actor alice           # run
b1 copy --id E01 --actor alice                   # analyse this copy, never the original
```

What you get: originals under `workspace\evidence_original_readonly\` (marked read-only), a signed `workspace\manifests\LAB01.manifest.json`, and a hash-chained custody log in `workspace\custody.db`. Work on `workspace\working_copies\`. Run `b1 manifest` again after you add evidence, because the manifest only lists what existed when it was signed.

For a teaching demo with no real data: `python scripts\generate_corpus.py --seed 1 --count 20 --out corpus`, then `b1 tamper-demo --case LAB01 --actor alice` shows the five attacks being caught.

## 2. Incident-response triage

Goal: freeze what was collected at the scene, then show later that it did not change.

```powershell
b1 --root IR-2024-017 init
b1 --root IR-2024-017 keygen
b1 --root IR-2024-017 register --case IR017 --id LOG01 --file C:\collect\auth.log --examiner bob --source "web01 /var/log" --timezone "Europe/London" --notes "collected via SSH 14:05 local"
b1 --root IR-2024-017 manifest --case IR017 --actor bob
b1 --root IR-2024-017 chain-check --case IR017   # also compares with the chain head signed in the manifest
```

Record the real acquisition time zone with `--timezone`; B1 stores it but timestamps are always UTC from the local clock. One workspace per incident keeps the ledgers apart (the chain is global per database).

When something looks wrong, `verify` tells you what kind:

| Output | Meaning |
|---|---|
| `MATCH UNCHANGED` | Size, SHA-256 and SHA-512 equal the signed manifest |
| `MISMATCH MODIFIED` | Same name, different bytes |
| `MISMATCH TRUNCATED` | Same name, shorter file |
| `NOT FOUND RENAMED` | Content found under another name (shown with `->`) |
| `NOT FOUND MISSING` | No file with that name or hash (a file that was renamed and modified also shows here) |

Exit code 1 means a problem was found (a mismatch, a missing file, a bad signature or a broken chain). `verify` never repairs anything; restore from your own backup.

## 3. Periodic integrity audit (Windows Task Scheduler or cron)

Goal: be told when stored evidence changes.

`audit.ps1` (run on Windows: the script ran twice, exit 0 on clean data and exit 1 after an original was changed):

```powershell
$b1    = "C:\b1\.venv\Scripts\b1.exe"
$root  = "C:\b1\workspace"
$log   = "C:\b1\audit-log.txt"
$stamp = (Get-Date).ToUniversalTime().ToString("s") + "Z"
$out   = & $b1 --root $root verify --case CASE1 --actor scheduler --reason "nightly audit" 2>&1
$code  = $LASTEXITCODE
Add-Content $log "[$stamp] exit=$code"
Add-Content $log $out
exit $code
```

Schedule it (not run, creates a task):

```powershell
schtasks /Create /SC DAILY /ST 02:00 /TN "B1 nightly audit" /TR "powershell -NoProfile -ExecutionPolicy Bypass -File C:\b1\audit.ps1"
```

Linux/macOS cron (not run):

```
0 2 * * * cd /srv/b1 && .venv/bin/b1 verify --case CASE1 --actor cron --reason "nightly audit" >> audit.log 2>&1 || echo "B1 audit failed" | mail -s "B1 alert" admin@example.org
```

Notes. Every audit appends one `VERIFY` event per file to the ledger, so the log grows; that is also your proof the audit ran. Verification needs only the public key, so the scheduled job does not need the passphrase. Back up the ledger regularly. This copy uses SQLite's online backup (run):

```powershell
python -c "import sqlite3; s=sqlite3.connect('workspace/custody.db'); d=sqlite3.connect('backup/custody-backup.db'); s.backup(d)"
```

Create the `backup` folder first and give each copy a dated name in your own scheme. A backup on the same disk does not protect against disk loss or an attacker with access to the machine.

## 4. Handoff between examiners

Goal: give a colleague the case so they can check it independently.

Send these items, and never the private key (`*.key.pem`):

- `evidence_original_readonly\`
- `manifests\CASE1.manifest.json`
- `keys\<key_id>.pub.pem`
- `custody.db`

The receiver recreates the layout and verifies (run, using a copy of the layout with only those items):

```powershell
b1 --root received verify --case CASE1 --actor bob --reason "handoff check"
b1 --root received chain-check --case CASE1
```

Expected: every file `MATCH UNCHANGED`, `signature: VALID`, `chain: OK`. Send the public key and key id by a different channel than the files (phone, signed email), otherwise an attacker who swaps the files can also swap the key. The receiver's `verify` adds `VERIFY` events to their copy of the ledger; their copy then differs from the sender's, which is normal. To continue the case, the receiver registers further evidence with their own workspace and key, or receives the signing key through your key-management procedure ([key-management.md](key-management.md)).

## 5. Verification package for a report or court

Goal: let a reader check your numbers without trusting you.

1. Export the report: `b1 export --case CASE1 --actor alice --format all` writes `reports\CASE1_report.pdf`, `.csv` and `.json`. Export runs a fresh verification first and exits 1 if anything is wrong, but still writes the files so you can show the failure.
2. Attach the signed manifest, the public key and its key id, and the PDF.
3. State in the document how the public key was handed over.

A reader with Python and `cryptography` can check the manifest signature alone, without B1's database (run against the repository sample; use your own key and manifest for a real case):

```powershell
python -c "from b1evidence.manifest.keys import load_public; from b1evidence.manifest.signing import read_envelope, verify_envelope; print(verify_envelope(read_envelope('samples/demo_case.manifest.json'), load_public('samples/demo_public_key.pem')))"
```

Output: `(True, 'ok')`. This needs `b1evidence` installed. Hashes in the manifest can then be compared with `Get-FileHash -Algorithm SHA256 <file>`. Read the limits in section 8 before claiming anything in a legal setting. B1 is a learning prototype, not a certified forensic tool.

## 6. Use the API from other tools

Goal: call B1 from a ticketing script or dashboard on the same machine. The API binds `127.0.0.1` by default. Set `B1_API_TOKEN` (and send `Authorization: Bearer ...`) if anything else on the machine can reach the port; do not expose it without TLS.

```powershell
b1 serve --port 5000
```

Verified calls (run against a live server):

```python
import json, urllib.request
base = "http://127.0.0.1:5000"
get = lambda p: json.loads(urllib.request.urlopen(base + p).read())

req = urllib.request.Request(base + "/evidence", method="POST",
      data=json.dumps({"case_id": "CASE1", "evidence_id": "E03",
                       "inbox_file": "s1_02_data.csv", "examiner": "api"}).encode(),
      headers={"Content-Type": "application/json"})
urllib.request.urlopen(req)                       # 201; file must be in workspace/inbox/

print(len(get("/evidence?case_id=CASE1")))        # list
print(get("/verify/CASE1")["ok"])                 # verify, appends VERIFY events
print(list(get("/export/CASE1?format=json")))     # full JSON report
print(get("/chain")["ok"])                        # chain validity
```

Only files placed in `workspace\inbox\` can be registered through the API; paths are rejected. A manifest is not created by the API: run `b1 manifest` after registering, because `/verify` checks against the signed manifest and ignores files registered after it was signed. For scripts that prefer the CLI, `b1 --json verify ...` prints the same result object (run; `ConvertFrom-Json` read `ok`, `signature.status` and `results[0].status`).

## 7. Research baseline for tamper-detection experiments

Goal: a reproducible reference to compare other detectors against.

```powershell
python scripts\generate_corpus.py --seed 3 --count 30 --out corpus3   # deterministic per seed
python scripts\validate.py                                             # run; prints metrics and RESULT: PASS
```

`validate.py` builds two corpora (seed 1 baseline, seed 2 held-out), applies five scenarios to every file, and rewrites `results\`:

| File | Content |
|---|---|
| `metrics.json`, `metrics.md` | Throughput, verification time, detection rate, false mismatch rate, signature and chain checks |
| `tamper_results.csv` | One row per file and scenario, with the expected and observed result |
| `split_manifest.csv` | Input hash per file, run role, result of two unchanged-file checks |
| `custody_events.csv` | Full ledger of each run |

Restore the committed numbers with `git checkout results/`. To add your own detector, read `results\tamper_results.csv` as ground truth and compare. The metric definitions and the five scenarios are in [test-and-validation-report.md](test-and-validation-report.md) and [tamper-test-results.md](tamper-test-results.md). Throughput depends on your machine and on a warm file cache.

## 8. What B1 does not prove

These are the PDF's stated limits plus the ones found in this repository ([limitations.md](limitations.md), [threat-model.md](threat-model.md)):

- **Authorship, lawfulness, truth.** A matching hash proves the bytes equal a digest recorded earlier. It does not show who made the file, whether it was lawfully acquired, or whether its content is true.
- **Anything before registration.** B1 cannot show a file was unchanged before it was registered.
- **Append-only is not immutable.** Anyone with write access to `custody.db` can drop the triggers or replace the file. Permissions, backups and off-host copies of signed manifests provide the real protection.
- **Tail truncation.** Events added after the last signed manifest can be deleted without detection. Sign after each batch and keep manifests elsewhere.
- **Weak identity.** On the CLI and in the UI `actor` is typed text. Opt-in RBAC (`users.json`) authorises a declared name, it does not authenticate it. Only API bearer tokens mapped to users bind an identity, and only when you enable them.
- **Time.** Timestamps come from the local clock and are not attested by a third party.
- **Read-only flag.** The owner can clear it. It is a safeguard, not security.
- **Renamed and modified.** A file changed and renamed at once is reported `MISSING`, not `RENAMED`.
- **Tested cases only.** 100 % detection was measured for five scenarios on generated corpora (one flipped bit, truncation, rename, replacement, deletion). Metadata-only changes that leave bytes alone, such as timestamps or NTFS alternate data streams, are not covered.
- **No real dataset.** No NIST CFReDS data has been used. Results come from generated files.
- **Not certified.** It has had no independent review or legal accreditation. NIST SP 800-86 dates from 2006; check current legal and organisational rules before real casework.

## Added in 0.2.0

### Scheduled audit
Goal: find tampering without a human starting a verification. Edit `scripts/schedule/b1-audit.ps1` (Windows Task Scheduler, or import `b1-audit-task.xml`) or `scripts/schedule/b1-audit.cron` (Linux/macOS). The job runs `b1 --root <root> audit --all --actor scheduled-audit`, writes `reports/audit_<utc>.json` and exits 1 when any case fails; wire that exit code to mail or monitoring. Add `--no-record` to keep the ledger unchanged. The XML task file is untested with `schtasks`. Limit: an audit run on the same host as the evidence cannot detect an attacker who also controls the host; keep signed manifests and backups elsewhere.

### RBAC lab
Goal: show that a reviewer can check evidence but not change it. `b1 user add --name root --role admin`, set `B1_ACTOR=root`, add `alice` (examiner) and `bob` (reviewer), then show `b1 register ... --actor bob` failing with exit 2 while `b1 audit --actor bob` passes. Teach the limit at the same time: the CLI trusts the name you type, so this is authorisation of a declared identity, not authentication. Tokens in `users.json` plus the API are the stronger path.

### Signed report handoff
Goal: give a client or court a report that proves it was not edited after export. Run `b1 export --case C --actor A --format all --sign`, send the report files, their `.sig` files and `keys/<key_id>.pub.pem` (through a separate trusted channel). The recipient runs `b1 verify-report --file C_report.pdf --public-key <pub.pem>`. The signature covers file bytes, so any edit fails. It proves integrity since export, not that the evidence itself is genuine.

### Inclusion proof for one custody event
Goal: show an event was in the signed ledger without sending the whole database. `b1 merkle-proof --event-id N --case C` prints the leaf hash, the sibling path and the signed root. A third party recomputes the root from those hashes.
