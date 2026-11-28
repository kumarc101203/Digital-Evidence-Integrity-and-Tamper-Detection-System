# Streamlit UI (optional)

A browser front end for the same workspace the CLI uses. It lives in `src/b1evidence/ui/app.py` and contains no integrity logic: each page calls the existing functions (`registry.register`, `create_manifest`, `verify_case`, `validate_chain`, `tamper.scenarios.run_demo`, `export_all`). The PDF lists Streamlit as optional.

## Install and launch

```powershell
pip install -e ".[ui]"          # or ".[dev,ui]" to also run the UI tests
b1 ui                           # http://127.0.0.1:8501
b1 --root D:\cases\ws ui --port 8600
```

`b1 ui` runs `python -m streamlit run src/b1evidence/ui/app.py` with `--server.address 127.0.0.1`, `--server.headless true` (no first-run e-mail prompt, no auto-opened browser) and usage statistics off. Open the URL yourself. Stop with Ctrl+C.

Without the wrapper, from the repository root:

```bash
streamlit run src/b1evidence/ui/app.py --server.address 127.0.0.1
```

Always pass `--server.address 127.0.0.1` when you call `streamlit run` directly; Streamlit's own default listens on all interfaces. The UI has no login. RBAC in the UI covers only audit and backup, and the actor is typed text.

## Workspace root and actor

The sidebar has two fields:

- **Workspace root**: defaults to the `B1_UI_ROOT` environment variable (set by `b1 --root ... ui`), else `default_root` from `configs/b1.toml` (`workspace`). Relative paths resolve against the directory you launched from.
- **Actor / examiner**: recorded in custody events for actions taken in the UI (sign, verify, export).

## Pages

| Page | What it does | Function called |
|---|---|---|
| Dashboard | Number of cases, evidence items and custody events; global chain status; per-case manifest signature status (signature only, no file hashing) | `list_evidence`, `validate_chain`, `verify_envelope` |
| Register evidence | Upload a file (written to a temporary directory, registered, then the temp copy is deleted) or pick a file from `<root>/inbox/`; enter case, evidence id, examiner, source, time zone, notes | `registry.register` |
| Evidence list | Table of registered evidence with a case filter | `list_evidence` |
| Sign manifest | Shows public key ids; generates a key pair if none exists; signs the case manifest | `generate_keypair`, `create_manifest` |
| Verify | Colour-coded result per file: green `MATCH`, red `MISMATCH`, orange `NOT FOUND`, with detail `UNCHANGED`/`MODIFIED`/`TRUNCATED`/`RENAMED`/`MISSING`, plus signature and chain status. Logs `VERIFY` events | `verify_case` |
| Custody log | All custody events with chain validity and an id filter | `list_events`, `validate_chain` |
| Tamper demo | Runs the five scenarios on a temporary disposable copy of the workspace (private keys excluded) and shows the per-scenario result | `tamper.scenarios.run_demo` |
| Reports | Verifies, writes CSV, JSON and PDF to `<root>/reports/`, offers download buttons | `verify_case`, `export_all` |
| Operations | Key list, the signed Merkle root of a case, **Run audit** and **Back up now**. Audit and backup follow RBAC when `users.json` exists (the sidebar shows the actor's role); the other pages are not RBAC-gated | `list_keys`, `read_envelope`, `ops.audit.audit`, `ops.backup.backup`, `rbac.require` |
| Validation metrics | Reads `results/metrics.json` (written by `scripts/validate.py`) and shows a table and two bar charts | none (reads the file) |

## What the UI never does

- It never reads private key files for display. Signing loads the key through `create_manifest` exactly as `b1 manifest` does; set `B1_KEY_PASSPHRASE` before `b1 ui` if your key is encrypted.
- It never tampers with the real workspace. The tamper demo works on a temporary copy that is deleted afterwards.
- It does not bind to other interfaces when started with `b1 ui`.

## Screenshots

The screenshots below were captured at version 0.1.0 and predate the Operations page; they were not refreshed for 0.2.0 because Playwright and a browser were not installed in the build environment (no `operations.png` exists). Regenerate with the steps below. Captured from a 4-file demo case on Windows with `scripts/ui_screenshots.py` (Playwright, Chromium):

| | |
|---|---|
| ![Dashboard](screenshots/dashboard.png) | ![Register](screenshots/register.png) |
| ![Evidence list](screenshots/evidence-list.png) | ![Sign manifest](screenshots/sign-manifest.png) |
| ![Verify](screenshots/verify.png) | ![Custody log](screenshots/custody-log.png) |
| ![Tamper demo](screenshots/tamper-demo.png) | ![Reports](screenshots/reports.png) |
| ![Validation metrics](screenshots/metrics.png) | |

To regenerate: start `b1 ui` on a workspace with a signed case, then

```powershell
pip install playwright
python -m playwright install chromium
python scripts\ui_screenshots.py
```

Playwright is not a project dependency.

## Tests

`tests/test_ui.py` is skipped when Streamlit is not installed. With it, the test imports the module and uses `streamlit.testing.v1.AppTest` to render the dashboard on a signed test case and run Verify, expecting `MATCH`.
