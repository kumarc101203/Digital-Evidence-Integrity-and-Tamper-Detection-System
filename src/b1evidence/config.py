"""Paths, defaults and input validation shared by all modules."""
from __future__ import annotations

import re
import tomllib
from pathlib import Path
from zoneinfo import ZoneInfo

ID_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
CHUNK_SIZE = 1 << 20  # 1 MiB, fixed by the B1 specification
ZERO_HASH = "0" * 64


class B1Error(Exception):
    """Expected, user-facing error."""


def load_config() -> dict:
    """Return defaults merged with the [b1] table of configs/b1.toml, if present."""
    p = Path("configs/b1.toml")
    cfg = {"default_root": "workspace", "tool_name": "b1evidence"}
    if p.is_file():
        cfg.update(tomllib.loads(p.read_text(encoding="utf-8")).get("b1", {}))
    return cfg


class Paths:
    """Runtime directory layout under a root."""

    def __init__(self, root):
        self.root = Path(root)
        self.originals = self.root / "evidence_original_readonly"
        self.working = self.root / "working_copies"
        self.manifests = self.root / "manifests"
        self.reports = self.root / "reports"
        self.keys = self.root / "keys"
        self.inbox = self.root / "inbox"
        self.db = self.root / "custody.db"

    def ensure(self):
        """Create every runtime directory under the root."""
        for d in (self.originals, self.working, self.manifests, self.reports, self.keys, self.inbox):
            d.mkdir(parents=True, exist_ok=True)


def check_id(value: str, label: str) -> str:
    """Return value if it matches ID_RE, else raise B1Error."""
    if not isinstance(value, str) or not ID_RE.match(value):
        raise B1Error(f"invalid {label}: must match {ID_RE.pattern}")
    return value


def check_timezone(name: str) -> str:
    """Return name if it is UTC or a valid IANA zone, else raise B1Error."""
    if name != "UTC":
        try:
            ZoneInfo(name)
        except Exception as exc:  # unknown key, bad format, missing tzdata
            raise B1Error(f"invalid timezone: {name!r}") from exc
    return name
