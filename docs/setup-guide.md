# Setup guide (Windows, PowerShell)

Run steps with expected output (Windows and Linux/macOS): [HOW_TO_RUN.md](HOW_TO_RUN.md). More fixes: [troubleshooting.md](troubleshooting.md). Index: [README.md](README.md).

## Requirements

- Windows 10/11, PowerShell 5.1 or later.
- Python 3.11 or newer (tested on 3.11.9). The `py` launcher is used below.
- Git.
- Internet access for `pip install` (dependencies: `cryptography`, `flask`, `reportlab`, plus `pytest` for development; `tzdata` on Windows for time zone names).

## Steps

```powershell
git clone https://github.com/kumarc101203/Digital-Evidence-Integrity-and-Tamper-Detection-System.git
cd Digital-Evidence-Integrity-and-Tamper-Detection-System
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev,ui]"     # drop ,ui to skip the optional Streamlit UI
pytest
python scripts\validate.py
```

Expected: `76 passed` from pytest with the `ui` extra (`73 passed, 1 skipped` without it), and `RESULT: PASS` from the validation script, which rewrites `results/metrics.json`, `results/metrics.md`, `results/tamper_results.csv`, `results/split_manifest.csv` and `results/custody_events.csv`. Throughput numbers vary with the machine.

Regenerate the sample artifacts with `python scripts\make_sample.py` (uses a throwaway key that is discarded; the committed public key then no longer matches the new files, so only run it if you intend to replace all of `samples/`).

## First run

See the demo in the [README](../README.md) and the [CLI reference](usage-cli.md). Keys are created with `b1 keygen`; set `$env:B1_KEY_PASSPHRASE` before it to encrypt the private key, and set it again for every later command that signs.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Activate.ps1 cannot be loaded because running scripts is disabled` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or skip activation and call `.venv\Scripts\python` and `.venv\Scripts\b1` directly. |
| `venv` creation fails with `Permission denied` on `python.exe` | Usually antivirus or an indexer locking the file. Delete `.venv` and retry; if `pip` is missing run `.venv\Scripts\python -m ensurepip --upgrade`. |
| `error: invalid timezone` | Use an IANA name such as `Asia/Kolkata` or `UTC`; on Windows `tzdata` is installed by `pip install -e .`. |
| `error: a private key already exists` | `b1 keygen` never overwrites. Use `b1 rotate-key` ([key-management.md](key-management.md)). |
| `error: no private key found` | Run `b1 keygen` for this `--root`. |
| `PermissionError` deleting `workspace\evidence_original_readonly\...` | Files are read-only on purpose: `attrib -R <file>` first, or `Remove-Item -Force`. |
| `Cannot load private key` | `B1_KEY_PASSPHRASE` must match the one used at `keygen`. |

## Optional hardening on Windows

Beyond the read-only attribute, deny write access on the originals directory, for example `icacls workspace\evidence_original_readonly /deny "%USERNAME%:(W,D)"`. This is documentation only; B1 does not run it.

## 0.2.0 additions

- Install with `pip install -e ".[dev,ui]"` to run all 76 tests (`73 passed, 1 skipped` without the `ui` extra).
- Optional pre-commit hooks (secrets scan, large-file and private-key guards): `pip install pre-commit`, then `pre-commit install`.
- Optional environment variables: `B1_API_TOKEN` (API bearer token), `B1_API_ROLE`, `B1_ACTOR` (declared actor for RBAC on the CLI), `B1_TSA_URL` (RFC 3161 endpoint), `B1_KEY_PASSPHRASE`.
- Docker is optional and unverified here: [docker.md](docker.md).
- Scheduled audit: copy and edit `scripts/schedule/b1-audit.ps1` (Windows Task Scheduler) or `scripts/schedule/b1-audit.cron` (Linux/macOS).
