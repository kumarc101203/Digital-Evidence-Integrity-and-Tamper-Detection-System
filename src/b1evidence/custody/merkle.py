"""RFC 6962 style Merkle tree over custody event hashes (leaf prefix 0x00, node prefix 0x01)."""
from __future__ import annotations
import hashlib


def _h(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def _leaf(event_hash: str) -> bytes:
    return _h(b"\x00" + bytes.fromhex(event_hash))


def _node(left: bytes, right: bytes) -> bytes:
    return _h(b"\x01" + left + right)


def _split(n: int) -> int:
    """Largest power of two strictly smaller than n (n >= 2)."""
    k = 1
    while k * 2 < n:
        k *= 2
    return k


def _root(leaves: list[bytes]) -> bytes:
    if not leaves:
        return _h(b"")
    if len(leaves) == 1:
        return leaves[0]
    k = _split(len(leaves))
    return _node(_root(leaves[:k]), _root(leaves[k:]))


def _path(m: int, leaves: list[bytes]) -> list[bytes]:
    if len(leaves) == 1:
        return []
    k = _split(len(leaves))
    if m < k:
        return _path(m, leaves[:k]) + [_root(leaves[k:])]
    return _path(m - k, leaves[k:]) + [_root(leaves[:k])]


def merkle_root(hashes: list[str]) -> str:
    """Hex Merkle root over event hashes (hex). Empty tree gives SHA-256 of the empty string."""
    return _root([_leaf(h) for h in hashes]).hex()


def inclusion_proof(hashes: list[str], index: int) -> list[str]:
    """Audit path (hex sibling hashes, leaf to root) for the leaf at 0-based index."""
    if not 0 <= index < len(hashes):
        raise IndexError("leaf index out of range")
    return [p.hex() for p in _path(index, [_leaf(h) for h in hashes])]


def verify_proof(leaf_hash: str, index: int, size: int, proof: list[str], root: str) -> bool:
    """Check an inclusion proof against a root (RFC 9162 section 2.1.3.2). Never raises on bad input."""
    try:
        if not 0 <= index < size:
            return False
        fn, sn, r = index, size - 1, _leaf(leaf_hash)
        for p in proof:
            if sn == 0:
                return False
            p = bytes.fromhex(p)
            if fn & 1 or fn == sn:
                r = _node(p, r)
                while not fn & 1 and fn != 0:
                    fn >>= 1
                    sn >>= 1
            else:
                r = _node(r, p)
            fn >>= 1
            sn >>= 1
        return sn == 0 and r.hex() == root
    except (ValueError, TypeError):
        return False
