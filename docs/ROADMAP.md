# Roadmap: what is left and what to upgrade

Source of the open items: [CHECKLIST.md](CHECKLIST.md). Nothing below is implemented unless stated.

## 1. Remaining items

### User to-dos (code cannot do these)

| Item | Why it is open | Steps |
|---|---|---|
| NIST CFReDS data set (checklist items in sections 2, 3, 12) | Choosing a set and reading its terms is a human decision | Pick the smallest suitable set on the NIST CFReDS site, read its description and terms, download it outside the repository, fill section 2 of `data/README.md` (URL, release, date, licence, size, SHA-256, schema, labels, time zone, limits), then `b1 register` it with `--source`. Do not commit the data |
| GitHub release | Needs the owner's account | `git tag v0.1.0`, `git push origin v0.1.0`, create the release on GitHub, attach nothing secret |
| Short demo video | Needs a screen recording | Record: `b1 init`, `keygen`, `register`, `manifest`, `verify`, `tamper-demo`, `export`, or the UI pages. 2-3 minutes. Link it from the README |

### Engineering gaps

| Item | Effort | Note |
|---|---|---|
| `docs/architecture.png` | 10 min | Export `docs/architecture.svg` to PNG with any browser or Inkscape and commit it. The environment used for the check had no renderer |
| Linux/macOS run of the README | 30 min | Commands are written for both but were only executed on Windows |
| Re-generate `samples/demo_report.*` | 5 min | Reports now include the case-level `SIGN_MANIFEST` event; the committed sample predates that change. Needs the demo private key, which is not in the repository, so a new demo case would have to be signed and the sample manifest replaced |

## 2. Upgrade ideas, prioritised

Effort: S under half a day, M 1-3 days, L a week or more. Benefit is for a forensic-lab or course-project use.

### High value, low effort

| # | Upgrade | Effort | Benefit |
|---|---|---|---|
| 1 | CI on GitHub Actions: `pip install -e ".[dev,ui]"`, `pytest`, `python scripts/validate.py` on push | S | Catches regressions; shows the "tests pass" definition of done automatically |
| 2 | API authentication (shared token header checked in `api/app.py`) | S | The API has none today and must stay on localhost; a token allows safe use behind a reverse proxy |
| 3 | Ledger backup command (`b1 backup`, SQLite online backup plus copy of manifests) | S | Limitations item 2 says backups are the real protection; today it is a manual step |
| 4 | Pre-commit with a secrets scan (for example `gitleaks`) and a `*.key.pem` block | S | Backs up the existing `.gitignore` and test |
| 5 | Verify option that does not append `VERIFY` events (`--no-record`; the library already has `record=False`) | S | Lets third parties check a copied package without altering its ledger copy |
| 6 | Architecture PNG | S | Closes the literal PDF item |

### Medium

| # | Upgrade | Effort | Benefit |
|---|---|---|---|
| 7 | Docker image (python slim, non-root, volume for `workspace/`) | S-M | One-command setup on any machine |
| 8 | Signed reports: sign the exported JSON report with the same key and ship a detached `.sig` | S-M | Report itself becomes tamper-evident, not only the manifest |
| 9 | Multi-user audit: named users with per-user keys, each custody event signed by its actor | M | `actor` is self-declared text today; this makes it attributable |
| 10 | Packaging to PyPI or a wheel on GitHub Releases | M | Installable without cloning |
| 11 | Standalone verifier script for third parties (public key plus manifest plus files, no database) | M | Court or client can verify without installing the whole system |
| 12 | Key rotation and revocation commands | M | Today documentation only; PDF only asks for documentation |
| 13 | Role-based authorization (examiner, reviewer, admin) on CLI and API | M | PDF extension; pairs with 2 and 9 |
| 14 | Directory and bulk ingest with progress and resumable runs | M | Needed for case folders with thousands of files |

### Larger, PDF extensions and forensic formats

| # | Upgrade | Effort | Benefit |
|---|---|---|---|
| 15 | External RFC 3161 timestamping of the chain head | M | Removes reliance on the local clock (limitations item 6) and proves the manifest existed at a time |
| 16 | Merkle-tree batching of events or evidence | M-L | Compact inclusion proofs for large cases; manifest signs one root |
| 17 | Hardware-backed key storage (TPM, YubiKey/PKCS#11, HSM) | L | Private key cannot be copied off the machine |
| 18 | E01/EWF and raw disk image support (read the container hash, verify segments) | L | Real forensic images instead of single files; needs a library such as `libewf` bindings |
| 19 | Optional anchoring of the chain head on a public ledger (separate extension) | L | Independent proof of existence; adds an external dependency and privacy review |
| 20 | Move from SQLite to a server database with write-only roles for the ledger | L | Real separation between writers and administrators |

### Suggested order

1, 6, 5, 3, 2, 4, then 11 and 15. Items 1 to 6 together take about one day and close the one literal PDF gap plus the most common operational risks.

## 3. Decisions for the user

- Whether to chase the CFReDS items now or leave them as a documented gap. They are the only substantive PDF requirement still open.
- Whether the "second capture" should become a real second acquisition (for example a CFReDS image) instead of a second generated corpus.
