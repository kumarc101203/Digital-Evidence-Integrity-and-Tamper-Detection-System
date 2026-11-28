"""Command line interface (argparse). Exit codes: 0 ok, 1 verification problem, 2 usage/input error."""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__, rbac
from .config import B1Error, Paths, load_config
from .custody.db import connect
from .custody.ledger import append_event, validate_chain
from .ingest import registry
from .ingest.hashing import stream_hash
from .manifest.keys import generate_keypair, list_keys, rotate_keypair
from .manifest.service import create_manifest
from .report.exporters import export_all
from .verify.verifier import verify_case


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="b1", description="Digital Evidence Integrity and Tamper Detection System")
    p.add_argument("--version", action="version", version=f"b1evidence {__version__}")
    p.add_argument("--root", default=load_config()["default_root"], help="workspace root (default: %(default)s)")
    p.add_argument("--json", action="store_true", help="machine-readable output where supported")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="create the workspace directories and database")
    sub.add_parser("keygen", help="generate an Ed25519 signing key pair in <root>/keys")
    r = sub.add_parser("register", help="register a file as evidence")
    r.add_argument("--case", required=True)
    r.add_argument("--id", required=True, help="evidence_id")
    r.add_argument("--file", required=True)
    r.add_argument("--examiner", required=True)
    r.add_argument("--source", default="")
    r.add_argument("--timezone", default="UTC")
    r.add_argument("--notes", default="")
    l = sub.add_parser("list", help="list registered evidence")
    l.add_argument("--case")
    c = sub.add_parser("copy", help="create a writable working copy of an original")
    c.add_argument("--id", required=True)
    c.add_argument("--actor", required=True)
    m = sub.add_parser("manifest", help="build and sign the manifest for a case")
    m.add_argument("--case", required=True)
    m.add_argument("--actor", required=True)
    m.add_argument("--timestamp-url", default=os.environ.get("B1_TSA_URL"), help="RFC 3161 TSA URL (default: env B1_TSA_URL; off if unset)")
    vt = sub.add_parser("verify-timestamp", help="check the RFC 3161 token saved for a case manifest")
    vt.add_argument("--case", required=True)
    v = sub.add_parser("verify", help="verify originals against the signed manifest (MATCH/MISMATCH/NOT FOUND)")
    v.add_argument("--case", required=True)
    v.add_argument("--actor", required=True)
    v.add_argument("--reason", default="scheduled verification")
    v.add_argument("--public-key", help="PEM public key (default: <root>/keys/<key_id>.pub.pem)")
    v.add_argument("--no-record", action="store_true", help="do not append VERIFY events to the custody ledger")
    k = sub.add_parser("chain-check", help="validate the custody hash chain")
    k.add_argument("--case", help="also compare with the chain head signed in this case's manifest")
    e = sub.add_parser("export", help="export csv/json/pdf report (runs a verification first)")
    e.add_argument("--case", required=True)
    e.add_argument("--actor", required=True)
    e.add_argument("--format", choices=["csv", "json", "pdf", "all"], default="all")
    e.add_argument("--public-key")
    e.add_argument("--sign", action="store_true", help="write a detached .sig next to each exported file")
    vr = sub.add_parser("verify-report", help="verify the detached signature of an exported report")
    vr.add_argument("--file", required=True)
    vr.add_argument("--public-key", help="PEM public key (default: <root>/keys/<key_id>.pub.pem from the .sig)")
    sub.add_parser("keys", help="list active, retired and public key ids")
    rk = sub.add_parser("rotate-key", help="retire the signing key and generate a new one (old manifests still verify)")
    rk.add_argument("--actor", required=True)
    h = sub.add_parser("hash", help="stream-hash a file (SHA-256/SHA-512), optionally against an expected SHA-256")
    h.add_argument("file")
    h.add_argument("--expect-sha256")
    h.add_argument("--progress", action="store_true", help="print progress to stderr")
    mp = sub.add_parser("merkle-proof", help="print and check a Merkle inclusion proof for a custody event")
    mp.add_argument("--event-id", type=int, required=True)
    mp.add_argument("--case", help="use the Merkle root and size signed in this case's manifest")
    us = sub.add_parser("user", help="manage RBAC users in <root>/users.json (first user must be admin; turns RBAC on)")
    usub = us.add_subparsers(dest="user_cmd", required=True)
    ua = usub.add_parser("add", help="add or replace a user")
    ua.add_argument("--name", required=True)
    ua.add_argument("--role", required=True, choices=rbac.ROLES)
    ua.add_argument("--token", help="API bearer token for this user (only its SHA-256 is stored)")
    usub.add_parser("list", help="list users and roles")
    ur = usub.add_parser("remove", help="remove a user")
    ur.add_argument("--name", required=True)
    bk = sub.add_parser("backup", help="back up custody.db, manifests and public keys (no private keys, no originals)")
    bk.add_argument("--dest", required=True, help="empty or new directory")
    rs = sub.add_parser("restore", help="restore a backup into a root that has no custody.db")
    rs.add_argument("--src", required=True)
    au = sub.add_parser("audit", help="verify all (or one) cases and write reports/audit_<utc>.json; exit 1 on any failure")
    au.add_argument("--case", help="audit only this case (default: every manifest)")
    au.add_argument("--all", action="store_true", help="audit every manifest (the default)")
    au.add_argument("--actor", required=True)
    au.add_argument("--no-record", action="store_true", help="do not append VERIFY events to the custody ledger")
    au.add_argument("--out", help="directory for the audit report (default: <root>/reports)")
    t = sub.add_parser("tamper-demo", help="apply the five tamper scenarios to a disposable copy and verify")
    t.add_argument("--case", required=True)
    t.add_argument("--actor", required=True)
    s = sub.add_parser("serve", help="run the Flask API (default 127.0.0.1; other hosts need B1_API_TOKEN)")
    s.add_argument("--port", type=int, default=5000)
    s.add_argument("--host", default="127.0.0.1")
    u = sub.add_parser("ui", help="launch the optional Streamlit UI on 127.0.0.1 (needs pip install -e .[ui])")
    u.add_argument("--port", type=int, default=8501)
    return p


def _tamper_demo(args) -> int:
    from .tamper.scenarios import run_demo
    bad = 0
    for r in run_demo(args.root, args.case, args.actor):
        bad += not r["detected"]
        print(f"{r['scenario']:10} {r['action']:50} -> {r['status']} / {r['detail']} {'(detected)' if r['detected'] else '(NOT DETECTED)'}")
    return 1 if bad else 0

def _verify_timestamp(args) -> int:
    from .manifest.signing import read_envelope
    from .manifest.timestamp import manifest_digest, verify_timestamp
    from .verify.verifier import manifest_path
    mp = manifest_path(args.root, args.case)
    try:
        token = mp.with_suffix(".tsr").read_bytes()
    except OSError as exc:
        raise B1Error(f"no timestamp token for case {args.case!r}: {exc}") from exc
    ok, why = verify_timestamp(token, manifest_digest(read_envelope(mp)["manifest"]))
    print(f"timestamp: {'VALID' if ok else 'INVALID'} ({why})")
    return 0 if ok else 1


def _verify_report(args) -> int:
    from pathlib import Path
    from .manifest.keys import load_public
    from .report.exporters import verify_file_signature
    pub = args.public_key
    if not pub:
        try:
            kid = json.loads(Path(args.file + ".sig").read_text(encoding="utf-8"))["key_id"]
        except (OSError, ValueError, KeyError) as exc:
            raise B1Error(f"cannot read {args.file}.sig: {exc}") from exc
        if not str(kid).isalnum():
            raise B1Error("signature has no valid key_id")
        pub = Paths(args.root).keys / f"{kid}.pub.pem"
    ok, why = verify_file_signature(args.file, load_public(pub))
    print(f"report signature: {'VALID' if ok else 'INVALID'} ({why})")
    return 0 if ok else 1


def _hash(args) -> int:
    def progress(done):
        print(f"\r{done} bytes", end="", file=sys.stderr, flush=True)
    size, h256, h512 = stream_hash(args.file, progress=progress if args.progress else None)
    if args.progress:
        print(file=sys.stderr)
    print(f"size={size} sha256={h256} sha512={h512}")
    if args.expect_sha256 and args.expect_sha256.strip().lower() != h256:
        print("MISMATCH: sha256 differs from --expect-sha256", file=sys.stderr)
        return 1
    return 0


def _merkle_proof(args) -> int:
    from .custody.ledger import list_events
    from .custody.merkle import inclusion_proof, merkle_root, verify_proof
    from .manifest.signing import read_envelope
    from .verify.verifier import manifest_path
    size = None
    root_expected = None
    if args.case:
        m = read_envelope(manifest_path(args.root, args.case))["manifest"]
        size, root_expected = m.get("merkle_leaf_count"), m.get("merkle_root")
        if root_expected is None:
            raise B1Error("manifest has no merkle_root (older manifest); re-sign it with 'b1 manifest'")
    conn = connect(Paths(args.root).db)
    try:
        hashes = [e["event_hash"] for e in list_events(conn)]
    finally:
        conn.close()
    hashes = hashes[:size] if size is not None else hashes
    if not 1 <= args.event_id <= len(hashes):
        raise B1Error(f"event {args.event_id} is outside the tree (1..{len(hashes)})")
    i = args.event_id - 1
    root = merkle_root(hashes)
    proof = inclusion_proof(hashes, i)
    ok = verify_proof(hashes[i], i, len(hashes), proof, root) and (root_expected is None or root == root_expected)
    print(json.dumps({"event_id": args.event_id, "leaf_event_hash": hashes[i], "index": i, "tree_size": len(hashes),
                      "root": root, "proof": proof, "verified": ok}, indent=2))
    return 0 if ok else 1


def _ui(args) -> int:
    import importlib.util
    import os
    import subprocess
    from pathlib import Path
    if importlib.util.find_spec("streamlit") is None:
        raise B1Error("Streamlit is not installed; run: pip install -e \".[ui]\"")
    app = Path(__file__).parent / "ui" / "app.py"
    env = dict(os.environ, B1_UI_ROOT=str(args.root))
    return subprocess.call([sys.executable, "-m", "streamlit", "run", str(app), "--server.address", "127.0.0.1",
                            "--server.port", str(args.port), "--server.headless", "true",
                            "--browser.gatherUsageStats", "false"], env=env)


def _run(args) -> int:
    paths = Paths(args.root)
    if args.cmd not in ("init", "serve", "ui"):  # RBAC: no-op unless <root>/users.json exists
        rbac.require(args.root, getattr(args, "actor", None) or getattr(args, "examiner", None)
                     or os.environ.get("B1_ACTOR"), args.cmd)
    if args.cmd == "init":
        paths.ensure()
        connect(paths.db).close()
        print(f"initialised {paths.root}")
    elif args.cmd == "keygen":
        print(f"generated key pair, key_id={generate_keypair(paths.keys)} (private key stays in {paths.keys}; never commit it)")
    elif args.cmd == "register":
        ev = registry.register(args.root, args.case, args.id, args.file, args.examiner, args.source, args.timezone, args.notes)
        print(f"registered {ev.evidence_id} sha256={ev.sha256} size={ev.byte_size}")
    elif args.cmd == "list":
        rows = registry.list_evidence(args.root, args.case)
        if args.json:
            print(json.dumps(rows, indent=2))
        for r in rows:
            if not args.json:
                print(f"{r['case_id']}\t{r['evidence_id']}\t{r['byte_size']}\t{r['sha256']}\t{r['original_name']}")
    elif args.cmd == "copy":
        print(f"working copy: {registry.make_working_copy(args.root, args.id, args.actor)}")
    elif args.cmd == "manifest":
        tsa = None
        if args.timestamp_url:
            from .manifest.timestamp import Rfc3161Provider
            tsa = Rfc3161Provider(args.timestamp_url)
        out, env = create_manifest(args.root, args.case, args.actor, timestamper=tsa)
        print(f"signed manifest written: {out} (key_id={env['key_id']})")
        if tsa:
            print(f"timestamp token written: {out.with_suffix('.tsr')}")
    elif args.cmd == "verify":
        res = verify_case(args.root, args.case, args.actor, args.reason, args.public_key, record=not args.no_record)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            for r in res["results"]:
                extra = f" -> {r['renamed_to']}" if r["renamed_to"] else ""
                print(f"{r['status']:9} {r['detail']:10} {r['evidence_id']}{extra}")
            print(f"signature: {res['signature']['status']} ({res['signature']['reason']})")
            print(f"merkle: {res['merkle']['reason']}")
            print(f"chain: {'OK' if res['chain']['ok'] else 'BROKEN at event ' + str(res['chain']['first_bad_event_id']) + ': ' + res['chain']['reason']}")
        return 0 if res["ok"] else 1
    elif args.cmd == "chain-check":
        from .manifest.signing import read_envelope
        from .verify.verifier import manifest_path
        head = None
        if args.case:
            m = read_envelope(manifest_path(args.root, args.case))["manifest"]
            head = (m["event_count"], m["chain_head"])
        conn = connect(paths.db)
        try:
            ok, bad, why = validate_chain(conn, head)
        finally:
            conn.close()
        print("chain OK" if ok else f"chain BROKEN at event {bad}: {why}")
        return 0 if ok else 1
    elif args.cmd == "export":
        res = verify_case(args.root, args.case, args.actor, "export", args.public_key)
        for p in export_all(args.root, args.case, res, args.format, args.actor, args.sign):
            print(f"wrote {p}")
        return 0 if res["ok"] else 1
    elif args.cmd == "verify-timestamp":
        return _verify_timestamp(args)
    elif args.cmd == "verify-report":
        return _verify_report(args)
    elif args.cmd == "keys":
        print(json.dumps(list_keys(paths.keys), indent=2))
    elif args.cmd == "rotate-key":
        old = list_keys(paths.keys)["active"]
        new = rotate_keypair(paths.keys)
        conn = connect(paths.db)
        try:
            append_event(conn, "system", args.actor, "KEY_ROTATE", f"old={old} new={new}")
        finally:
            conn.close()
        print(f"rotated signing key: {old} -> {new} (old private key moved to {paths.keys / 'retired'})")
    elif args.cmd == "hash":
        return _hash(args)
    elif args.cmd == "merkle-proof":
        return _merkle_proof(args)
    elif args.cmd == "user":
        if args.user_cmd == "add":
            rbac.add_user(args.root, args.name, args.role, args.token)
            print(f"user {args.name} ({args.role}) saved; RBAC is on")
        elif args.user_cmd == "remove":
            rbac.remove_user(args.root, args.name)
            print(f"user {args.name} removed")
        else:
            print(json.dumps(rbac.list_users(args.root), indent=2))
    elif args.cmd == "backup":
        from .ops.backup import backup
        info = backup(args.root, args.dest)
        print(f"backed up {len(info['files'])} files to {args.dest} (private keys and originals are not included)")
    elif args.cmd == "restore":
        from .ops.backup import restore
        r = restore(args.root, args.src)
        print(f"restored {r['files']} files; chain OK, {r['event_count']} events, head {r['chain_head']}")
    elif args.cmd == "audit":
        from .ops.audit import audit
        ok, rep, path = audit(args.root, [args.case] if args.case else None, args.actor, not args.no_record, args.out)
        for c in rep["cases"]:
            print(f"{c['case_id']}: {'PASS' if c['ok'] else 'FAIL'}" + (f" ({c['error']})" if "error" in c else ""))
        print(f"audit {'PASS' if ok else 'FAIL'}; report {path}")
        return 0 if ok else 1
    elif args.cmd == "tamper-demo":
        return _tamper_demo(args)
    elif args.cmd == "serve":
        if args.host not in ("127.0.0.1", "localhost", "::1") and not os.environ.get("B1_API_TOKEN"):
            raise B1Error("refusing to bind a non-loopback host without B1_API_TOKEN")
        from .api.app import run
        run(args.root, args.port, args.host)
    elif args.cmd == "ui":
        return _ui(args)
    return 0


def main(argv=None) -> int:
    """Parse argv, run the command and map B1Error/OSError/ValueError to exit code 2."""
    try:
        return _run(_parser().parse_args(argv))
    except B1Error as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
