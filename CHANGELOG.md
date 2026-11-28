# Changelog

## Unreleased
- Docs: `docs/CHECKLIST.md` (strict PDF checklist), `docs/ROADMAP.md`, `docs/USE_CASES.md`.
- Fix: validation now retains `results/split_manifest.csv`, `results/custody_events.csv` and an `expected_detail` column (PDF matrix evidence); exported reports include case-level custody events such as `SIGN_MANIFEST`.
- Feature: optional Streamlit UI (`src/b1evidence/ui/app.py`, extra `.[ui]`, `b1 ui` subcommand bound to 127.0.0.1) with dashboard, register, evidence list, sign, verify, custody log, tamper demo, reports and metrics pages; smoke tests in `tests/test_ui.py`; screenshots in `docs/screenshots/`.
- Refactor: tamper demo logic moved to `tamper.scenarios.run_demo` and shared by the CLI and UI (CLI output unchanged).
- Docs: `docs/pdf-alignment.md` traceability matrix; `docs/ui.md`; research question and lab boundary added to `docs/threat-model.md`.
- Docs: added `docs/README.md` (index), `docs/HOW_TO_RUN.md` (Windows PowerShell and Linux/macOS), `docs/troubleshooting.md`, `docs/key-management.md`, `docs/modules.md`, `docs/tamper-test-results.md`, `docs/test-corpus.md`, `docs/sample-forensic-report.md`.
- Docs: CLI reference gains option defaults and exit-code details; API reference gains error cases, curl examples and response shapes; README quickstart covers Windows and Linux/macOS.
- Docstrings added to public functions and classes that had none (no behaviour change).

## 0.1.0

- Initial full build of B1: streaming SHA-256/SHA-512 hashing, case model, read-only originals and working copies.
- Append-only, hash-chained `custody_event` table with SQLite triggers.
- Ed25519 signed canonical-JSON manifest; keys generated at runtime.
- Verification with MATCH / MISMATCH / NOT FOUND and rename detection.
- Tamper scenarios, CSV/JSON/PDF reports, CLI (`b1`), Flask API.
- Validation script, generated corpora, signed sample manifest, documentation set.
- Licence: MIT (assumed; the requester did not specify one).
