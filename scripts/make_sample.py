"""Build samples/ with a throwaway demo key (private key lives in a temp dir and is discarded)."""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from generate_corpus import generate  # noqa: E402

from b1evidence.config import Paths  # noqa: E402
from b1evidence.ingest.registry import register  # noqa: E402
from b1evidence.manifest.keys import generate_keypair  # noqa: E402
from b1evidence.manifest.service import create_manifest  # noqa: E402
from b1evidence.report.exporters import export_all  # noqa: E402
from b1evidence.verify.verifier import verify_case  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "samples"
CASE = "DEMO-001"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        meta = generate(t / "corpus", seed=7, count=20)
        small = [m for m in meta if m["size"] <= 70_000][:6]
        root = t / "root"
        for i, m in enumerate(small):
            register(root, CASE, f"DEMO-E{i + 1:02d}", t / "corpus" / m["name"], "demo.examiner", "generated benign corpus", "UTC")
        kid = generate_keypair(Paths(root).keys)
        create_manifest(root, CASE, "demo.examiner")
        pub = Paths(root).keys / f"{kid}.pub.pem"
        res = verify_case(root, CASE, "demo.examiner", "sample generation", pub)
        assert res["ok"], res
        export_all(root, CASE, res, "all", "demo.examiner")
        shutil.copyfile(Paths(root).manifests / f"{CASE}.manifest.json", OUT / "demo_case.manifest.json")
        shutil.copyfile(pub, OUT / "demo_public_key.pem")
        for ext in ("csv", "json", "pdf"):
            shutil.copyfile(Paths(root).reports / f"{CASE}_report.{ext}", OUT / f"demo_report.{ext}")
    print(f"wrote samples to {OUT} (demo key id {kid}; private key discarded)")


if __name__ == "__main__":
    main()
