"""Canonical JSON: sorted keys, compact separators, UTF-8."""
from __future__ import annotations

import json


def canonical_bytes(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
