# Roadmap: what is left and what to upgrade

Status at version 0.2.0. Source of the open items: [CHECKLIST.md](CHECKLIST.md). "Implemented" means code and tests exist and the item is listed in [CHANGELOG.md](../CHANGELOG.md).

## 1. Remaining items

### User to-dos (code cannot do these)

| Item | Why it is open | Steps |
|---|---|---|
| NIST CFReDS data set (checklist sections 2, 3, 12) | The site answered, but no readable dataset terms were found, so nothing was downloaded ([data/README.md](../data/README.md) section 2 has the details and a small candidate) | Pick a set, read its terms, download outside the repository, fill section 2 of `data/README.md`, `b1 register` it with `--source`. Do not commit the data |
| GitHub release v0.2.0 | Needs the owner's account; publishing is a separate step from the build | Tag `v0.2.0`, push, create the release with [RELEASE_NOTES_v0.2.0.md](RELEASE_NOTES_v0.2.0.md), attach nothing secret |
| Short demo video | Needs a screen recording | Record `b1 init`, `keygen`, `register`, `manifest`, `verify`, `tamper-demo`, `export`, or the UI pages. 2-3 minutes; link from the README. Design note below |
| Docker image build | Docker was not installed here | `docker build -t b1evidence:0.2.0 .` and report any error ([docker.md](docker.md)) |
| CI first run | The workflow needs a push to GitHub | Push and check the Actions tab |
| UI screenshots for 0.2.0 | No browser or Playwright in the build environment | Follow [ui.md](ui.md) to regenerate and add `operations.png` |
| Linux/macOS run of the README | Commands were only executed on Windows | 30 minutes |
| Re-generate `samples/demo_report.*` | The demo private key is not in the repository, so the committed sample cannot be re-signed | Sign a new demo case and replace the sample manifest |

## 2. Implemented in 0.2.0 (from the earlier upgrade list)

| Item | Version |
|---|---|
| CI on GitHub Actions | 0.2.0 (workflow written; first run pending) |
| API authentication (bearer token) | 0.2.0 |
| Ledger backup and restore command | 0.2.0 |
| Pre-commit with secrets scan and `*.key.pem` block | 0.2.0 |
| Verify without appending events (`--no-record`) | 0.2.0 |
| Architecture PNG | 0.2.0 |
| Docker image definition | 0.2.0 (written, not built) |
| Signed reports (detached `.sig`) | 0.2.0 |
| Key rotation command | 0.2.0 (revocation lists not done) |
| Role-based authorization | 0.2.0 (opt-in; CLI actor is declared text) |
| External RFC 3161 timestamping | 0.2.0 (request and token check; no CMS or TSA-chain validation; mock-tested) |
| Merkle tree over events | 0.2.0 (signed root and inclusion proofs; not evidence batching) |
| Large-file hashing helper (`b1 hash`) | 0.2.0 |
| Scheduled audit helper | 0.2.0 |

## 3. Not implemented, with reasons and design notes

| Item | Reason it was dropped from 0.2.0 |
|---|---|
| Multi-user audit with per-user signing keys | Needs key distribution and a trust model per user; RBAC plus tokens covers the common case first |
| PyPI or wheel publishing | Needs an account and a decision about the package name; `pip install -e .` works today |
| Standalone third-party verifier script | Large enough for its own release; `b1 verify` with `--no-record` and the public key covers it for now |
| Directory and bulk ingest with resumable runs | Not requested for this release |
| Blockchain anchoring | Adds an external dependency and a privacy review; see note |
| Hardware-backed keys | Needs hardware that was not available to test; see note |
| E01/EWF and raw disk image support | Needs a container parser library and test images; see note |
| Server database | Changes the deployment model; see note |

### Design notes

**Blockchain anchoring.** Publish only the signed `chain_head` (or `merkle_root`) and `merkle_leaf_count`, never evidence data. A small `anchor` command would send the 32-byte digest to an OpenTimestamps calendar or an Ethereum transaction and store the receipt next to the manifest like the `.tsr`. Verification checks the receipt against the manifest digest. Risks: fees, privacy review of what the digest reveals, and dependence on an external network. Do it only after RFC 3161 has been exercised on a real TSA.

**Hardware-backed keys.** Replace `load_private` with a signer interface (`sign(bytes) -> signature`) and add a PKCS#11 or TPM implementation. Ed25519 support differs between tokens, so check the device first (many support ECDSA P-256 only), which may need a second algorithm in the envelope. Private keys never leave the device, so `rotate-key` becomes a provisioning step. Needs a physical test device.

**E01/EWF.** Add an optional extra with `libewf` bindings. Register the container file as evidence as today, then read the stored acquisition hash from the container metadata and compare it with the recomputed hash. Verifying per-segment hashes needs sample images with known hashes. Keep it a separate command (`b1 hash --format ewf`) so the core stays dependency-free.

**Server database.** Move the ledger to PostgreSQL with a write-only role for the application (insert only on `custody_event`, no update or delete grants), a separate admin role, and append-only enforced by grants instead of SQLite triggers. The hash chain and signed manifests stay unchanged, so verification code mostly keeps working. Requires connection handling, migrations and a deployment story.

**PyPI publishing.** Choose the name, build with `python -m build`, upload to TestPyPI first with a scoped token held only in CI secrets, then add a release workflow triggered by tags. Verify the wheel installs in a clean venv and that `b1 --version` matches the tag.

**Demo video.** Script: 2-3 minutes. Show `init`, `keygen`, two `register` calls, `manifest`, `verify` (MATCH), edit one byte of an original (clear read-only first), `verify` (MISMATCH, exit 1), `merkle-proof`, `audit`. Record at 1080p with a terminal font of at least 18 pt, no real keys on screen, and upload as unlisted or attach it to the release.

## 4. Decisions for the user

- Whether to chase the CFReDS items now or keep them as a documented gap. They are the only substantive PDF requirement still open.
- Whether the "second capture" should become a real second acquisition instead of a second generated corpus.
- Whether to keep opt-in RBAC or make it the default in a later version (a breaking change).
