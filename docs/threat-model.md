# Threat model

## Research question and lab boundary (PDF milestone 1)

- **Research question:** can a small local registry (streamed SHA-256/SHA-512, a hash-chained custody table and an Ed25519-signed manifest) detect every deliberate alteration in the five tested scenarios, with no false mismatches on unchanged files, and tell a rename apart from a byte-level change?
- **Dataset (0.2.0 unchanged):** self-generated benign corpus, seed 1 for the baseline and seed 2 as the held-out second capture ([data/README.md](../data/README.md)). No CFReDS data in this version.
- **Ground truth:** the tamper scenario applied to each file, recorded in `results/tamper_results.csv`, never inside the files.
- **Lab boundary:** one workstation, local files only, API and UI bound to `127.0.0.1`, tamper actions only on disposable copies marked `.b1_disposable`. No real case data, no network targets.

## Scope and assets

| Asset | Where | Why it matters |
|---|---|---|
| Original evidence bytes | `evidence_original_readonly/` | Subject of integrity claims. |
| Recorded hashes and metadata | `evidence` table, signed manifest | Reference values for verification. |
| Custody history | `custody_event` table | Shows who did what and when. |
| Signing private key | `keys/<key_id>.key.pem` | Whoever holds it can sign a false manifest. |
| Public key and key id | `keys/<key_id>.pub.pem`, `samples/demo_public_key.pem` | Trust anchor for signature verification. |

Assumed trusted: the Python environment, the examiner's workstation OS at the time of registration, and the public key distribution channel. Not in scope: attackers with root/administrator control of the workstation during registration, side channels, and network attacks (the API is local-only).

## Threats and mitigations

| # | Threat (STRIDE) | Attack | Mitigation in B1 | Residual risk |
|---|---|---|---|---|
| T1 | Tampering | Edit, truncate, replace evidence bytes | Verification recomputes SHA-256/SHA-512 and size against the signed manifest; any difference gives `MISMATCH` | None for the tested cases; detects only, does not prevent |
| T2 | Tampering | Rename a file to hide it | `NOT FOUND` plus hash search reports `RENAMED` with the new name, distinct from `MISMATCH` | A renamed file whose content was also changed reports `MISSING` |
| T3 | Repudiation / Tampering | Edit a custody event | Hash chain: `event_hash` covers content and `previous_event_hash`; `chain-check` reports the first bad event | An attacker who rewrites the **whole** chain and the DB is detected only if the signed `chain_head` in a manifest no longer matches |
| T4 | Tampering | `UPDATE`/`DELETE` custody rows through the app or SQL | SQLite triggers abort both | Anyone with file access can `DROP TRIGGER`; the chain still exposes the edit |
| T5 | Tampering | Delete the last events (tail truncation) | `validate_chain` compares against `event_count` and `chain_head` in the signed manifest | Events after the last manifest can be dropped undetected; sign manifests often and store copies off-host |
| T6 | Tampering | Forge or alter the manifest | Ed25519 signature over canonical JSON; any field change fails verification | Valid only if the public key is authentic |
| T7 | Spoofing | Substitute the public key and re-sign | Key id (first 16 hex chars of SHA-256 of the raw public key) is in the manifest and must match the key used | Distribute the public key and key id by a separate trusted channel |
| T8 | Information disclosure | Private key leaks via repo | `.gitignore` excludes `keys/` and `*.pem` (only `samples/demo_public_key.pem` allowed); a test scans for `PRIVATE KEY`; optional encryption with env var `B1_KEY_PASSPHRASE` | Key on disk is protected only by file permissions and the passphrase |
| T9 | Elevation / Tampering | Clear the read-only attribute on originals | Read-only is a safeguard; verification still catches the change | The file owner can clear it. Use NTFS ACLs (`icacls`) or WORM storage for real enforcement |
| T10 | Tampering | Replace the whole SQLite file | Manifest and report copies exist outside the DB; manifest signature still verifies | A replaced DB with a forged history is only caught if a trusted manifest copy exists |
| T11 | Tampering | Path traversal through the API | `POST /evidence` accepts only a file name inside `inbox/`, resolved and checked | Without `B1_API_TOKEN` the API has no authentication; keep it on 127.0.0.1 |
| T12 | Tampering | Clock manipulation | Timestamps are recorded in UTC; optional RFC 3161 token for a manifest | System clock is trusted unless a `.tsr` exists; the token check is limited (see T15) |
| T13 | Tampering | Evidence altered before registration | Not detectable | Hashes prove consistency since acquisition only |
| T14 | Tampering | Rewrite or drop individual events inside a signed range | Merkle root and leaf count are signed in the manifest; `verify` recomputes the root and `b1 merkle-proof` proves one event is in it | An attacker with the signing key can re-sign; events after the last manifest are not covered |
| T15 | Repudiation | Backdate a manifest | Optional RFC 3161 token over the manifest digest (`.tsr`) | `verify-timestamp` checks only the granted status and the digest, not the CMS signature or TSA chain (use `openssl ts -verify`); no live TSA was used in testing |
| T16 | Elevation | User acts beyond their role | Opt-in RBAC from `users.json` on every CLI command and API route; last admin protected | CLI actor is declared text, not authenticated; a file editor can change `users.json` |
| T17 | Spoofing / Information disclosure | Unauthenticated or sniffed API access | `B1_API_TOKEN` bearer token, `hmac.compare_digest`, default deny (401) when enabled, token hashes only in `users.json`; non-loopback `serve --host` refuses to start without a token | Token travels in a header: use TLS in front; UI has no login |
| T18 | Denial / Tampering | Loss or replacement of the database | `b1 backup` (SQLite online backup, SHA-256 list) and `b1 restore` (refuses a non-empty root, checks hashes and chain) | Backups exclude originals, `users.json` and private keys; a backup on the same disk shares its fate |
| T19 | Tampering | Edit an exported report | Detached Ed25519 `.sig` (`export --sign`, `verify-report`) | Proves integrity since export only; needs the public key from a trusted channel |
| T20 | Information disclosure | Old private key left behind after rotation | `rotate-key` moves it to `keys/retired/` (git-ignored, excluded from backups) | The retired key is still on disk until you move it offline |

## Security practices in the code

- SQL is parameterised; identifiers are validated by regex `^[A-Za-z0-9_.-]{1,64}$`; timezone must be valid IANA or `UTC`.
- Stored file names are generated (`<evidence_id>__<basename>`), never taken as paths.
- No debug mode, no key material in source, keys generated at runtime, `generate_keypair` refuses to overwrite an existing private key.
- Tamper functions refuse to run unless the target root contains the `.b1_disposable` marker, which only `make_disposable` creates, and disposable copies exclude private keys.
