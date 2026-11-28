"""Streaming hashing in binary mode, 1 MiB chunks."""
from __future__ import annotations

import hashlib

from ..config import CHUNK_SIZE


def stream_hash(path, chunk_size: int = CHUNK_SIZE, progress=None) -> tuple[int, str, str]:
    """Return (size, sha256_hex, sha512_hex) computed in one pass; progress(bytes_done) is called per chunk if given."""
    h256, h512, size = hashlib.sha256(), hashlib.sha512(), 0
    with open(path, "rb") as f:
        while chunk := f.read(chunk_size):
            h256.update(chunk)
            h512.update(chunk)
            size += len(chunk)
            if progress:
                progress(size)
    return size, h256.hexdigest(), h512.hexdigest()
