"""The version string is defined in three places and must agree."""
import re
from pathlib import Path

import b1evidence

ROOT = Path(__file__).resolve().parent.parent


def test_versions_agree():
    py = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M).group(1)
    cff = re.search(r"^version: (\S+)", (ROOT / "CITATION.cff").read_text(encoding="utf-8"), re.M).group(1)
    assert b1evidence.__version__ == py == cff == "0.2.0"
