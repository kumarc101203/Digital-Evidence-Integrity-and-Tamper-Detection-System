"""Full validation: throughput, verification time, detection rate, false mismatches, signature and chain checks.

Writes results/metrics.json, results/metrics.md, results/tamper_results.csv, results/split_manifest.csv, results/custody_events.csv. Exit 0 only if detection is 100%
and there are 0 false mismatches.
"""
from __future__ import annotations

import csv
import json
import platform
import shutil
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from generate_corpus import generate  # noqa: E402

from b1evidence import __version__  # noqa: E402
from b1evidence.config import CHUNK_SIZE, Paths  # noqa: E402
from b1evidence.custody.db import connect  # noqa: E402
from b1evidence.custody.ledger import validate_chain  # noqa: E402
from b1evidence.ingest.hashing import stream_hash  # noqa: E402
from b1evidence.ingest.registry import register  # noqa: E402
from b1evidence.manifest.keys import generate_keypair, load_public  # noqa: E402
from b1evidence.manifest.service import create_manifest  # noqa: E402
from b1evidence.manifest.signing import read_envelope, verify_envelope, write_envelope  # noqa: E402
from b1evidence.tamper import scenarios as sc  # noqa: E402
from b1evidence.verify.verifier import manifest_path, verify_case  # noqa: E402

RUNS = [("baseline_and_tamper", 1, 30), ("held_out_second_corpus", 2, 30)]
ROOT = Path(__file__).resolve().parent.parent


def run_one(label: str, seed: int, count: int, tmp: Path, rows: list, split: list, events: list) -> dict:
    corpus = tmp / f"corpus{seed}"
    meta = generate(corpus, seed, count)
    root = tmp / f"root{seed}"
    total = sum(m["size"] for m in meta)

    t = time.perf_counter()
    for m in meta:
        stream_hash(corpus / m["name"])
    hash_s = time.perf_counter() - t

    for i, m in enumerate(meta):
        register(root, "VAL", f"E{i:02d}", corpus / m["name"], "validator", "generated corpus")
    kid = generate_keypair(Paths(root).keys)
    create_manifest(root, "VAL", "validator")
    pub = Paths(root).keys / f"{kid}.pub.pem"

    # false mismatches: unchanged files verified twice
    t = time.perf_counter()
    r1 = verify_case(root, "VAL", "validator", "false-mismatch run 1", pub)
    verify_s = time.perf_counter() - t
    r2 = verify_case(root, "VAL", "validator", "false-mismatch run 2", pub)
    checks = len(r1["results"]) + len(r2["results"])
    false_mm = sum(x["status"] != "MATCH" for x in r1["results"] + r2["results"])
    # split manifest: per-file input hash, which run/role it belongs to, and its unchanged-file check outcome
    role = "baseline (tamper scenarios applied)" if seed == 1 else "held-out (not used for tuning)"
    for i, m in enumerate(meta):
        split.append([label, seed, role, f"E{i:02d}", m["name"], m["size"], stream_hash(corpus / m["name"])[1],
                      r1["results"][i]["status"], r2["results"][i]["status"]])

    # tamper: every scenario on every file, on a disposable copy
    work = sc.make_disposable(root, tmp / f"work{seed}")
    detected = attempted = 0
    for m_i, m in enumerate(meta):
        stored = f"E{m_i:02d}__{m['name']}"
        for name in sc.SCENARIOS:
            note = sc.APPLY[name](work, stored)
            res = verify_case(work, "VAL", "validator", name, pub, evidence_ids={f"E{m_i:02d}"}, record=False)
            x = res["results"][0]
            ok = x["status"] != "MATCH" and x["detail"] == sc.EXPECTED_DETAIL[name]
            attempted += 1
            detected += ok
            rows.append([label, seed, x["evidence_id"], name, note, sc.EXPECTED_DETAIL[name], x["status"], x["detail"], "yes" if ok else "NO"])
            sc.restore(work, root, stored)

    # signature: valid passes, altered manifest fails
    env = read_envelope(manifest_path(root, "VAL"))
    pk = load_public(pub)
    sig_valid = verify_envelope(env, pk)[0]
    env["manifest"]["evidence"][0]["sha256"] = "0" * 64
    sig_tampered_rejected = not verify_envelope(env, pk)[0]

    # chain: valid passes, altered event fails (copy DB, drop trigger, edit one event)
    conn = connect(Paths(root).db)
    chain_valid = validate_chain(conn)[0]
    events += [[label, seed, *(e[k] for k in e.keys())] for e in conn.execute("SELECT * FROM custody_event ORDER BY event_id")]
    conn.close()
    dbcopy = tmp / f"chain{seed}.db"
    shutil.copyfile(Paths(root).db, dbcopy)
    raw = sqlite3.connect(dbcopy)
    raw.execute("DROP TRIGGER custody_event_no_update")
    raw.execute("UPDATE custody_event SET reason = 'edited' WHERE event_id = 3")
    raw.commit()
    raw.close()
    c2 = connect(dbcopy)
    chain_tampered_rejected = not validate_chain(c2)[0]
    c2.close()

    return {
        "label": label, "seed": seed, "files": count, "total_bytes": total,
        "hash_throughput_mb_s": round(total / 1e6 / hash_s, 1), "hash_time_s": round(hash_s, 3),
        "verification_time_s": round(verify_s, 3), "verification_mb_s": round(total / 1e6 / verify_s, 1),
        "tamper_attempts": attempted, "tamper_detected": detected,
        "detection_rate_pct": round(100 * detected / attempted, 2),
        "unchanged_checks": checks, "false_mismatches": false_mm,
        "false_mismatch_rate_pct": round(100 * false_mm / checks, 2),
        "signature_valid_passes": sig_valid, "signature_altered_rejected": sig_tampered_rejected,
        "chain_valid_passes": chain_valid, "chain_altered_rejected": chain_tampered_rejected,
    }


def main() -> int:
    rows: list = []
    split: list = []
    events: list = []
    with tempfile.TemporaryDirectory() as t:
        runs = [run_one(l, s, c, Path(t), rows, split, events) for l, s, c in RUNS]
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(
        {"tool_version": __version__, "chunk_size_bytes": CHUNK_SIZE, "scenarios": list(sc.SCENARIOS), "python": platform.python_version(), "platform": platform.platform(), "runs": runs},
        indent=2) + "\n")
    with open(out / "tamper_results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run", "seed", "evidence_id", "scenario", "action", "expected_detail", "status", "detail", "detected_as_expected"])
        w.writerows(rows)
    with open(out / "split_manifest.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run", "seed", "role", "evidence_id", "name", "size", "sha256", "unchanged_check_1", "unchanged_check_2"])
        w.writerows(split)
    with open(out / "custody_events.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run", "seed", "event_id", "evidence_id", "actor", "action", "timestamp_utc", "reason", "previous_event_hash", "event_hash"])
        w.writerows(events)
    keys = [k for k in runs[0] if k not in ("label",)]
    md = [f"# Validation metrics (b1evidence {__version__}, Python {platform.python_version()}, {platform.system()})", "",
          "| Metric | " + " | ".join(r["label"] for r in runs) + " |", "|---|" + "---|" * len(runs)]
    md += [f"| {k} | " + " | ".join(str(r[k]) for r in runs) + " |" for k in keys]
    (out / "metrics.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    good = all(r["detection_rate_pct"] == 100 and r["false_mismatches"] == 0 and r["signature_valid_passes"]
               and r["signature_altered_rejected"] and r["chain_valid_passes"] and r["chain_altered_rejected"] for r in runs)
    print("RESULT:", "PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
