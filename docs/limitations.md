# Limitations

1. **What a hash proves.** A matching SHA-256/SHA-512 shows the bytes equal the digest recorded at registration. It does not prove authorship, lawful acquisition or truthfulness, and it cannot show the item was unchanged before registration.
2. **Append-only is not immutable.** SQLite triggers and the hash chain make edits detectable and block normal use, but anyone with write access to `custody.db` can drop triggers or replace the file. Use OS permissions, backups and off-host copies of signed manifests.
3. **Tail truncation.** Events appended after the last signed manifest can be removed without detection. Sign after every batch of actions and store manifests elsewhere.
4. **Read-only originals** rely on the Windows read-only attribute (`os.chmod`), which the owner can clear. It is not a security boundary. Verification still detects any change.
5. **Weak identity.** RBAC is opt-in (`users.json`). On the CLI and in the UI the actor is typed text (`--actor`, `B1_ACTOR`), so RBAC authorises a declared name and does not authenticate a person. Only API bearer tokens mapped to users bind an identity. Without `B1_API_TOKEN` the API has no authentication and must stay on `127.0.0.1`; with it, put TLS in front. The UI has no login. `users.json` and token hashes are plain files that anyone with file access can edit.
6. **Time.** Timestamps use the local system clock. Optional RFC 3161 tokens (`b1 manifest --timestamp-url`) bind a manifest to a TSA time, but `b1 verify-timestamp` only checks the granted status and the manifest digest inside the token. It does not validate the CMS signature or the TSA certificate chain; use `openssl ts -verify`. The code was tested against a mock TSA, not a live one.
7. **Rename detection** looks for another file in the originals directory with the recorded SHA-256 and the same size. A renamed and modified file is reported `MISSING`.
8. **Scope of the validation claim.** 100% detection is claimed only for the five scenarios on the generated corpora (see [test report](test-and-validation-report.md)): flip one bit of one byte, truncate to half, rename, replace with inverted content, delete. Other attacks, such as metadata-only changes (timestamps, NTFS alternate data streams) that leave the bytes untouched, are not modelled and not claimed.
9. **Hash throughput numbers** are measured on a warm file cache with Python `hashlib`; cold-disk performance will be lower.
10. **Legal.** NIST SP 800-86 dates from 2006. Check current legal and organisational requirements before using the tool for real casework; B1 is a learning and prototype system.
11. **CFReDS.** No NIST CFReDS data set was downloaded or used (see [data/README.md](../data/README.md)).
12. **Single global chain.** One chain covers all cases in a database; concurrent writers are serialised by SQLite (`BEGIN IMMEDIATE`) but multi-host use is unsupported.
13. **Backups.** `b1 backup` covers the database, manifests, public keys and `key_id.txt`. It does not copy original evidence files, `users.json`, retired or private keys. Back those up at OS level. `b1 restore` only fills an empty root.
14. **Merkle root.** It is computed over events 1..N at signing time and signed, so it adds compact inclusion proofs. It does not stop an attacker who can rewrite the ledger and has the signing key. Events after the last manifest are not covered.
15. **Docker.** The Dockerfile and compose file were written but the image was never built here (no Docker available).

## Key backup and rotation
The full procedure, with file layout and compromise handling, is in [key-management.md](key-management.md). Rotation has a command since 0.2.0 (`b1 rotate-key`); backup of the private key stays a manual procedure. Summary of the manual steps:


**Backup.** After `b1 keygen`, copy `workspace/keys/<key_id>.key.pem` to offline, access-controlled storage (encrypted USB or a vault), separate from the evidence and from the repository. Store the passphrase (`B1_KEY_PASSPHRASE`) separately. Publish `<key_id>.pub.pem` and the key id through a trusted channel (for example in the case file and in this repository for the demo key only). Never commit `*.key.pem`.

**Rotation.** B1 supports one private key per keys directory and refuses to overwrite it. To rotate:

1. Verify all cases with the old key (`b1 verify`) and keep the old public key and old signed manifests as an archive; they remain valid because each manifest records its `key_id`.
2. Move the old private key to offline archive (or destroy it if policy allows) and remove it from `keys/`.
3. Run `b1 keygen` to create the new pair, then `b1 manifest --case <ID> --actor <name>` for each active case. The new manifest records the new `key_id`.
4. Record the rotation in the case notes. A compromised key needs the same steps plus a note that manifests signed by it after the compromise date are untrusted.

Verification of old manifests needs the old public key: pass it with `b1 verify --public-key <path>`.

## Possible extensions

Implemented in 0.2.0: RBAC (opt-in), API bearer token, RFC 3161 timestamping, Merkle root, key rotation command. Still open: hardware-backed keys (HSM, TPM), anchoring of the chain head on a public ledger, E01/EWF parsing, a server database, per-user signing keys. Design notes: [ROADMAP.md](ROADMAP.md). (A Streamlit UI now exists; see [ui.md](ui.md).)
