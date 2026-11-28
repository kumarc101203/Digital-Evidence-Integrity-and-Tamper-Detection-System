# Key management

B1 signs each case manifest with one Ed25519 key. Key handling is intentionally small: `b1 keygen` creates a pair, `b1 rotate-key` and `b1 keys` (0.2.0) handle rotation, and backup of the key file and revocation are documented procedures, not code.

## Files

`b1 keygen` writes three files to `<root>/keys/` (default `workspace/keys/`):

| File | Content | Sensitivity |
|---|---|---|
| `<key_id>.key.pem` | PKCS#8 PEM private key. Encrypted with `BestAvailableEncryption` if `B1_KEY_PASSPHRASE` was set when `keygen` ran, otherwise unencrypted. Mode `0600` on POSIX; Windows ignores the mode. | Secret. Never commit or share. |
| `<key_id>.pub.pem` | SPKI PEM public key. | Public. Needed by anyone verifying. |
| `key_id.txt` | The key id. | Public. |

The key id is the first 16 hex characters of SHA-256 over the raw 32-byte public key. Each manifest records its `key_id`, and verification refuses a public key whose id differs.

`.gitignore` excludes `*.key.pem`, `keys/` and all `*.pem` except `samples/demo_public_key.pem`. A test (`tests/test_manifest.py`) fails if the repository contains `PRIVATE KEY` text.

## Passphrase

```powershell
$env:B1_KEY_PASSPHRASE = "a long passphrase"   # before b1 keygen and before every b1 manifest
```

```bash
export B1_KEY_PASSPHRASE="a long passphrase"
```

Only signing (`b1 manifest`) needs the private key. `verify`, `export`, `list`, `chain-check` and the API use the public key only. A wrong or missing passphrase gives `error: cannot load private key (passphrase wrong or missing in B1_KEY_PASSPHRASE?)`. A lost passphrase cannot be recovered; the key must be rotated.

## Backup

1. Run `b1 keygen`.
2. Copy `<key_id>.key.pem` to offline, access-controlled storage (encrypted USB or a vault), away from the evidence and the repository.
3. Store the passphrase separately from the key file.
4. Publish `<key_id>.pub.pem` and the key id through a trusted channel (the case file, a signed email). Verifiers must obtain the public key independently of the evidence they check.
5. Test the backup: restore it into a scratch directory and sign a throwaway manifest.

## Rotation

### Rotation command (0.2.0)

```powershell
b1 rotate-key --actor alice     # needs the admin role when RBAC is on
b1 keys                         # {"active": ..., "retired": [...], "public": [...]}
```

`rotate-key` moves the active private key to `keys/retired/<key_id>.key.pem` (it is not deleted), creates a new pair, rewrites `key_id.txt` and appends a `KEY_ROTATE` event. Every old `<key_id>.pub.pem` stays in `keys/`, so manifests signed earlier still verify through the key id they name. Signing uses only top-level `keys/*.key.pem`, so retired keys are never picked. Cases keep their old manifest until you run `b1 manifest` again. If a passphrase is set, `B1_KEY_PASSPHRASE` is used for the new key. Move `keys/retired/` to offline storage once you no longer need it.

### Manual rotation (before 0.2.0, still valid)

B1 keeps one private key per keys directory and refuses to create another while a `*.key.pem` exists.

1. Verify every case with the old key (`b1 verify`). Archive the old public key and the signed manifests; each manifest names its `key_id`, so old manifests stay verifiable.
2. Move the old private key to offline archive (or destroy it if policy allows) and remove it from `keys/`.
3. Run `b1 keygen`, then `b1 manifest --case <ID> --actor <name>` for each active case. The new manifest records the new `key_id`.
4. Record the rotation in the case notes.

To check an old manifest after rotation, pass the archived public key:

```
b1 verify --case <ID> --actor <name> --public-key path\to\<old_key_id>.pub.pem
```

Note that `b1 manifest` overwrites `manifests/<case>.manifest.json`; copy the old manifest to the archive first.

## Compromise

Treat manifests signed after the suspected compromise date as untrusted, generate a new key as above, re-verify all evidence against the original hashes recorded in the database, re-sign, and note the incident in the case record. The custody chain cannot be rewritten (see [threat-model.md](threat-model.md), key theft).

## Demo key

`samples/demo_public_key.pem` (key id `93a62d0c88a644b5`) belongs to a throwaway key whose private half was discarded. It exists only so the committed sample manifest can be verified; see [sample-forensic-report.md](sample-forensic-report.md).

## Not provided

Hardware-backed keys (HSM/TPM), multiple signers, key revocation lists and scheduled automatic rotation are not implemented; see the design notes in [ROADMAP.md](ROADMAP.md) and [limitations.md](limitations.md).

## Backup (0.2.0)

`b1 backup` never copies private keys. Back up `<key_id>.key.pem` and `keys/retired/` yourself, as described above. `backup` copies public keys and `key_id.txt` only.
