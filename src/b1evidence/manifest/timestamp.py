"""Optional RFC 3161 timestamping of the canonical manifest digest. Off unless a provider is passed."""
from __future__ import annotations
import hashlib
import os
import urllib.request
from typing import Protocol

from ..config import B1Error

_SHA256_ALG = bytes.fromhex("300d06096086480165030402010500")  # AlgorithmIdentifier sha256, NULL params


class TimestampProvider(Protocol):
    """Anything that turns a SHA-256 digest into a timestamp response (DER bytes)."""

    def stamp(self, digest: bytes) -> bytes: ...


def _der(tag: int, content: bytes) -> bytes:
    n = len(content)
    if n < 0x80:
        length = bytes([n])
    else:
        b = n.to_bytes((n.bit_length() + 7) // 8, "big")
        length = bytes([0x80 | len(b)]) + b
    return bytes([tag]) + length + content


def _der_int(n: int) -> bytes:
    b = n.to_bytes(n.bit_length() // 8 + 1, "big")  # extra leading byte keeps it positive
    return _der(0x02, b)


def build_request(digest: bytes, nonce: int | None = None) -> bytes:
    """DER TimeStampReq: version 1, SHA-256 message imprint, nonce, certReq TRUE."""
    if len(digest) != 32:
        raise B1Error("timestamp digest must be 32 bytes (SHA-256)")
    nonce = int.from_bytes(os.urandom(8), "big") if nonce is None else nonce
    imprint = _der(0x30, _SHA256_ALG + _der(0x04, digest))
    return _der(0x30, _der_int(1) + imprint + _der_int(nonce) + _der(0x01, b"\xff"))


class Rfc3161Provider:
    """Stamps digests with an RFC 3161 time stamping authority over HTTP."""

    def __init__(self, url: str):
        if not url.lower().startswith(("http://", "https://")):
            raise B1Error("timestamp URL must start with http:// or https://")
        self.url = url

    def stamp(self, digest: bytes) -> bytes:
        """POST a TimeStampReq and return the raw TimeStampResp."""
        req = urllib.request.Request(self.url, data=build_request(digest),
                                     headers={"Content-Type": "application/timestamp-query"})
        with urllib.request.urlopen(req, timeout=15) as resp:  # noqa: S310 (scheme checked above)
            return resp.read()


class MockProvider:
    """Test double: returns a granted TimeStampResp-shaped blob that embeds the digest."""

    def stamp(self, digest: bytes) -> bytes:
        return _der(0x30, _der(0x30, _der_int(0)) + _der(0x30, _der(0x04, digest)))


def _read_tlv(data: bytes, pos: int) -> tuple[int, int, int]:
    """Return (tag, content_start, content_end) of the DER element at pos."""
    tag, first = data[pos], data[pos + 1]
    if first < 0x80:
        start, n = pos + 2, first
    else:
        k = first & 0x7F
        start, n = pos + 2 + k, int.from_bytes(data[pos + 2:pos + 2 + k], "big")
    if start + n > len(data):
        raise ValueError("truncated DER")
    return tag, start, start + n


def verify_timestamp(token: bytes, manifest_digest: bytes) -> tuple[bool, str]:
    """Check the response status is granted and the manifest digest occurs in it.

    ponytail: full CMS signature and TSA chain validation is not done here; use `openssl ts -verify`.
    """
    try:
        tag, s, _ = _read_tlv(token, 0)
        tag2, s2, e2 = _read_tlv(token, s)  # PKIStatusInfo
        tag3, s3, e3 = _read_tlv(token, s2)  # status INTEGER
        if tag != 0x30 or tag2 != 0x30 or tag3 != 0x02:
            return False, "not a TimeStampResp"
        status = int.from_bytes(token[s3:e3], "big")
    except (IndexError, ValueError):
        return False, "malformed timestamp response"
    if status not in (0, 1):
        return False, f"timestamp not granted (status {status})"
    if manifest_digest not in token:
        return False, "manifest digest not found in timestamp token"
    return True, "ok (digest present; run `openssl ts -verify` for TSA signature and chain)"


def manifest_digest(manifest: dict) -> bytes:
    """SHA-256 over the canonical manifest bytes (the same bytes that are signed)."""
    from .canonical import canonical_bytes
    return hashlib.sha256(canonical_bytes(manifest)).digest()
