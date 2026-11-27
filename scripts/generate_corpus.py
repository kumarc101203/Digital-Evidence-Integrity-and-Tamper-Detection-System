"""Generate a deterministic, benign test corpus (documents, logs, CSV, PNG, ZIP, binary)."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import random
import struct
import zipfile
import zlib
from pathlib import Path


def _png(rng: random.Random, w: int, h: int) -> bytes:
    raw = b"".join(b"\x00" + bytes(rng.randrange(256) for _ in range(w * 3)) for _ in range(h))
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def _text(rng, n):
    words = "evidence custody hash chain audit case report seal copy verify digest archive log entry".split()
    out, size = [], 0
    while size < n:
        line = " ".join(rng.choice(words) for _ in range(rng.randint(5, 14))) + "\n"
        out.append(line)
        size += len(line)
    return "".join(out).encode()[:n]


def generate(out: Path, seed: int, count: int) -> list[dict]:
    if not 20 <= count <= 50:
        raise SystemExit("count must be 20-50")
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    sizes = [7, 1024, 4096, 65536, 300_000, 1_048_576, 1_048_577, 4_000_000, 16_000_000]
    kinds = ["doc.txt", "log.log", "data.csv", "image.png", "bundle.zip", "blob.bin"]
    meta = []
    for i in range(count):
        kind = kinds[i % len(kinds)]
        name = f"s{seed}_{i:02d}_{kind}"
        n = sizes[i % len(sizes)] if i % 7 else rng.choice([2048, 500_000, 2_500_000])
        ext = kind.rsplit(".", 1)[1]
        if ext == "png":
            side = max(4, min(300, int((n / 3) ** 0.5)))
            data = _png(rng, side, side)
        elif ext == "zip":
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("a.txt", _text(rng, min(n, 200_000)))
                z.writestr("b.bin", rng.randbytes(min(n, 200_000)))
            data = buf.getvalue()
        elif ext == "csv":
            data = ("id,value\n" + "".join(f"{j},{rng.random():.6f}\n" for j in range(n // 12 + 1))).encode()[:max(n, 9)]
        elif ext in ("txt", "log"):
            data = _text(rng, n)
        else:
            data = rng.randbytes(n)
        (out / name).write_bytes(data)
        meta.append({"name": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    (out / "corpus_manifest.json").write_text(json.dumps({"seed": seed, "files": meta}, indent=2) + "\n")
    return meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--count", type=int, default=30)
    ap.add_argument("--out", default="corpus")
    a = ap.parse_args()
    m = generate(Path(a.out), a.seed, a.count)
    print(f"generated {len(m)} files, {sum(f['size'] for f in m)} bytes in {a.out}")
