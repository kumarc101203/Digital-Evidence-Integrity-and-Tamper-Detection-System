import hashlib
import json
import sqlite3
from pathlib import Path

import pytest

from b1evidence.config import Paths
from b1evidence.ingest.registry import register
from b1evidence.manifest.keys import generate_keypair
from b1evidence.manifest.service import create_manifest


@pytest.fixture
def case(tmp_path):
    """A registered, signed case with 3 small files. Returns (root, pub_key_path, source_files)."""
    root = tmp_path / "root"
    srcs = []
    for i, data in enumerate([b"alpha" * 100, b"bravo" * 5000, bytes(range(256)) * 40]):
        p = tmp_path / f"src{i}.bin"
        p.write_bytes(data)
        srcs.append(p)
        register(root, "C1", f"E{i}", p, "tester", "unit test")
    kid = generate_keypair(Paths(root).keys)
    create_manifest(root, "C1", "tester")
    return root, Paths(root).keys / f"{kid}.pub.pem", srcs


@pytest.fixture
def case_root(tmp_path):
    """Registered case with one file a.txt as evidence E1 (used by test_tamper.py)."""
    root = tmp_path / "root"
    p = tmp_path / "a.txt"
    p.write_bytes(b"some evidence bytes")
    register(root, "C1", "E1", p, "tester", "unit test")
    generate_keypair(Paths(root).keys)
    create_manifest(root, "C1", "tester")
    return root
