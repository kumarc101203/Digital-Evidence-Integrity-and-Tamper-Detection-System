# Documentation index

Start with [HOW_TO_RUN.md](HOW_TO_RUN.md) to run the project, then read the rest by topic.

## Use

| Document | Content |
|---|---|
| [HOW_TO_RUN.md](HOW_TO_RUN.md) | Step-by-step run guide for Windows PowerShell and Linux/macOS: install, tests, demo, tamper test, reports, API, validation |
| [setup-guide.md](setup-guide.md) | Requirements, installation, optional Windows hardening |
| [usage-cli.md](usage-cli.md) | Every `b1` command and option, exit codes |
| [api-reference.md](api-reference.md) | Every HTTP endpoint with examples |
| [troubleshooting.md](troubleshooting.md) | Windows, Linux/macOS and B1 error fixes, FAQ |
| [key-management.md](key-management.md) | Key files, passphrase, backup, rotation, compromise |
| [docker.md](docker.md) | Dockerfile and compose: build, run, volume, API token (image not built here) |
| [ui.md](ui.md) | Optional Streamlit UI: install, launch, pages, screenshots |
| [USE_CASES.md](USE_CASES.md) | Practical workflows: lab intake, incident response, scheduled audit, handoff, court package, API, research |

## Design

| Document | Content |
|---|---|
| [architecture.md](architecture.md), [architecture.svg](architecture.svg) | Components, data flow and diagram |
| [modules.md](modules.md) | Module-by-module reference of `src/b1evidence` |
| [data-dictionary.md](data-dictionary.md) | Every table, manifest and report field |
| [threat-model.md](threat-model.md) | Assets, threats, mitigations, residual risk |
| [design-decisions.md](design-decisions.md) | Assumptions, layout adaptation, licence choice |
| [limitations.md](limitations.md) | What B1 does not do or prove |
| [pdf-alignment.md](pdf-alignment.md) | Every PDF requirement with status, evidence and deviations |
| [CHECKLIST.md](CHECKLIST.md) | Strict tick-box checklist of the PDF with verdict and open items |
| [ROADMAP.md](ROADMAP.md) | Remaining items and prioritised upgrades |

## Evidence and results

| Document | Content |
|---|---|
| [test-and-validation-report.md](test-and-validation-report.md) | Test suite, experiment matrix, metrics |
| [tamper-test-results.md](tamper-test-results.md) | Per-scenario tamper results and method |
| [test-corpus.md](test-corpus.md) | How the corpus is generated and what it contains |
| [sample-forensic-report.md](sample-forensic-report.md) | The committed signed manifest and sample reports |
| [../data/README.md](../data/README.md) | Data provenance record and CFReDS placeholder |
| [../results/metrics.md](../results/metrics.md) | Raw metrics from `scripts/validate.py` |

## Project

| Document | Content |
|---|---|
| [../README.md](../README.md) | Overview, features, quickstart, layout |
| [../CHANGELOG.md](../CHANGELOG.md) | Release history |
| [RELEASE_NOTES_v0.2.0.md](RELEASE_NOTES_v0.2.0.md) | Release notes for 0.2.0 |
| [../SECURITY.md](../SECURITY.md) | Reporting a vulnerability |
| [../CONTRIBUTING.md](../CONTRIBUTING.md) | How to contribute |
| [../LICENSE](../LICENSE) | MIT licence |
| [../notebooks/README.md](../notebooks/README.md) | Notes on why no notebooks are used |
