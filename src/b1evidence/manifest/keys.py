"""Ed25519 key handling. Keys are generated at runtime only; rotation retires old private keys, never deletes them."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from ..config import B1Error

PASSPHRASE_ENV = "B1_KEY_PASSPHRASE"


def key_id_of(public_key: Ed25519PublicKey) -> str:
    """First 16 hex characters of SHA-256 over the raw public key."""
    raw = public_key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return hashlib.sha256(raw).hexdigest()[:16]


def _encryption():
    pw = os.environ.get(PASSPHRASE_ENV)
    return serialization.BestAvailableEncryption(pw.encode()) if pw else serialization.NoEncryption()


def generate_keypair(keys_dir) -> str:
    """Create a new key pair in keys_dir. Refuses if a private key already exists. Returns key_id."""
    keys_dir = Path(keys_dir)
    keys_dir.mkdir(parents=True, exist_ok=True)
    if any(keys_dir.glob("*.key.pem")):
        raise B1Error("a private key already exists in the keys directory; refusing to overwrite")
    priv = Ed25519PrivateKey.generate()
    kid = key_id_of(priv.public_key())
    priv_path = keys_dir / f"{kid}.key.pem"
    priv_path.write_bytes(priv.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, _encryption()))
    try:
        os.chmod(priv_path, 0o600)  # owner-only on POSIX; limited effect on Windows
    except OSError:
        pass
    pub = priv.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    (keys_dir / f"{kid}.pub.pem").write_bytes(pub)
    (keys_dir / "key_id.txt").write_text(kid + "\n", encoding="utf-8")
    return kid


def rotate_keypair(keys_dir) -> str:
    """Move the active private key to keys/retired/, generate a new pair and return its key_id. Public keys are kept."""
    keys_dir = Path(keys_dir)
    old = sorted(keys_dir.glob("*.key.pem"))
    if not old:
        raise B1Error("no private key found; run 'b1 keygen' first")
    retired = keys_dir / "retired"
    retired.mkdir(exist_ok=True)
    for f in old:
        f.replace(retired / f.name)
    return generate_keypair(keys_dir)


def list_keys(keys_dir) -> dict:
    """Return {"active": key_id or None, "retired": [key_id], "public": [key_id]} for a keys directory."""
    keys_dir = Path(keys_dir)
    ids = lambda pattern, d: sorted(p.name.removesuffix(pattern) for p in d.glob("*" + pattern))
    active = ids(".key.pem", keys_dir)
    return {"active": active[0] if active else None, "retired": ids(".key.pem", keys_dir / "retired"),
            "public": ids(".pub.pem", keys_dir)}


def load_private(keys_dir, key_id: str | None = None) -> tuple[Ed25519PrivateKey, str]:
    """Load the private key (passphrase from B1_KEY_PASSPHRASE) and return it with its key_id."""
    keys_dir = Path(keys_dir)
    files = [keys_dir / f"{key_id}.key.pem"] if key_id else sorted(keys_dir.glob("*.key.pem"))
    if not files or not files[0].is_file():
        raise B1Error("no private key found; run 'b1 keygen' first")
    pw = os.environ.get(PASSPHRASE_ENV)
    try:
        priv = serialization.load_pem_private_key(files[0].read_bytes(), pw.encode() if pw else None)
    except (TypeError, ValueError) as exc:
        raise B1Error(f"cannot load private key (passphrase wrong or missing in {PASSPHRASE_ENV}?)") from exc
    return priv, key_id_of(priv.public_key())


def load_public(path) -> Ed25519PublicKey:
    """Load an Ed25519 public key from a PEM file."""
    try:
        pub = serialization.load_pem_public_key(Path(path).read_bytes())
    except (OSError, ValueError) as exc:
        raise B1Error(f"cannot load public key {path}") from exc
    if not isinstance(pub, Ed25519PublicKey):
        raise B1Error("not an Ed25519 public key")
    return pub
