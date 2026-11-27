"""Command line interface (argparse). Exit codes: 0 ok, 1 verification problem, 2 usage/input error."""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .config import B1Error, Paths, load_config
from .custody.db import connect
from .custody.ledger import validate_chain
from .ingest import registry
from .manifest.keys import generate_keypair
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
    v = sub.add_parser("verify", help="verify originals against the signed manifest (MATCH/MISMATCH/NOT FOUND)")
    v.add_argument("--case", required=True)
    v.add_argument("--actor", required=True)
    v.add_argument("--reason", default="scheduled verification")
    v.add_argument("--public-key", help="PEM public key (default: <root>/keys/<key_id>.pub.pem)")
    k = sub.add_parser("chain-check", help="validate the custody hash chain")
    k.add_argument("--case", help="also compare with the chain head signed in this case's manifest")
    e = sub.add_parser("export", help="export csv/json/pdf report (runs a verification first)")
    e.add_argument("--case", required=True)
    e.add_argument("--actor", required=True)
    e.add_argument("--format", choices=["csv", "json", "pdf", "all"], default="all")
    e.add_argument("--public-key")
    t = sub.add_parser("tamper-demo", help="apply the five tamper scenarios to a disposable copy and verify")
    t.add_argument("--case", required=True)
    t.add_argument("--actor", required=True)
    s = sub.add_parser("serve", help="run the local Flask API on 127.0.0.1")
    s.add_argument("--port", type=int, default=5000)
    return p


def _tamper_demo(args) -> int:
    import shutil
    import tempfile
    from pathlib import Path
    from .tamper import scenarios as sc
    ev = registry.list_evidence(args.root, args.case)
    if not ev:
        raise B1Error("no evidence for this case")
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        work = sc.make_disposable(args.root, Path(tmp) / "case")
        for name in sc.SCENARIOS:
            target = ev[0]["stored_name"]
            note = sc.APPLY[name](work, target)
            res = verify_case(work, args.case, args.actor, f"tamper-demo {name}",
                              public_key_path=_pub(args.root, args.case), record=False)
            r = [x for x in res["results"] if x["stored_name"] == target][0]
            ok = r["status"] != "MATCH" and r["detail"] == sc.EXPECTED_DETAIL[name]
            bad += not ok
            print(f"{name:10} {note:50} -> {r['status']} / {r['detail']} {'(detected)' if ok else '(NOT DETECTED)'}")
            sc.restore(work, args.root, target)
    return 1 if bad else 0


def _pub(root, case_id):
    from .manifest.signing import read_envelope
    from .verify.verifier import manifest_path
    return Paths(root).keys / f"{read_envelope(manifest_path(root, case_id))['key_id']}.pub.pem"


def _run(args) -> int:
    paths = Paths(args.root)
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
        out, env = create_manifest(args.root, args.case, args.actor)
        print(f"signed manifest written: {out} (key_id={env['key_id']})")
    elif args.cmd == "verify":
        res = verify_case(args.root, args.case, args.actor, args.reason, args.public_key)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            for r in res["results"]:
                extra = f" -> {r['renamed_to']}" if r["renamed_to"] else ""
                print(f"{r['status']:9} {r['detail']:10} {r['evidence_id']}{extra}")
            print(f"signature: {res['signature']['status']} ({res['signature']['reason']})")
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
        for p in export_all(args.root, args.case, res, args.format, args.actor):
            print(f"wrote {p}")
        return 0 if res["ok"] else 1
    elif args.cmd == "tamper-demo":
        return _tamper_demo(args)
    elif args.cmd == "serve":
        from .api.app import run
        run(args.root, args.port)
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
