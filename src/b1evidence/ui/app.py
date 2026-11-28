"""Streamlit front end for B1. A thin layer: every action calls an existing b1evidence function.

Run: `streamlit run src/b1evidence/ui/app.py` or `b1 ui`. Workspace root: sidebar field, default from the
B1_UI_ROOT environment variable, else configs/b1.toml (default `workspace`). Binds to localhost only via `b1 ui`.
Private keys are never read for display; only public key ids and signed manifests are shown.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from b1evidence import __version__, rbac
from b1evidence.config import B1Error, Paths, load_config
from b1evidence.custody.db import connect
from b1evidence.custody.ledger import list_events, validate_chain
from b1evidence.ingest import registry
from b1evidence.manifest.keys import generate_keypair, list_keys, load_public
from b1evidence.manifest.service import create_manifest
from b1evidence.manifest.signing import read_envelope, verify_envelope
from b1evidence.ops.audit import audit
from b1evidence.ops.backup import backup
from b1evidence.report.exporters import export_all
from b1evidence.tamper.scenarios import run_demo
from b1evidence.verify.verifier import manifest_path, verify_case

PAGES = ["Dashboard", "Register evidence", "Evidence list", "Sign manifest", "Verify", "Custody log",
         "Tamper demo", "Reports", "Validation metrics", "Operations"]
COLOURS = {"MATCH": "green", "MISMATCH": "red", "NOT FOUND": "orange", "VALID": "green", "INVALID": "red"}


def badge(text: str) -> str:
    """Markdown colour badge for a status word."""
    return f":{COLOURS.get(text, 'gray')}[**{text}**]"


def case_ids(root) -> list[str]:
    """Distinct case ids that have registered evidence."""
    return sorted({e["case_id"] for e in registry.list_evidence(root)})


def chain_status(root, expected_head=None) -> dict:
    """Custody chain validity as a dict (ok, first_bad_event_id, reason, events)."""
    paths = Paths(root)
    if not paths.db.exists():
        return {"ok": True, "first_bad_event_id": None, "reason": "no database yet", "events": 0}
    conn = connect(paths.db)
    try:
        ok, bad, why = validate_chain(conn, expected_head)
        return {"ok": ok, "first_bad_event_id": bad, "reason": why, "events": len(list_events(conn))}
    finally:
        conn.close()


def signature_status(root, case_id: str) -> tuple[str, str]:
    """Check only the manifest signature (no evidence hashing). Returns (status, reason)."""
    mp = manifest_path(root, case_id)
    if not mp.is_file():
        return "NO MANIFEST", "run Sign manifest first"
    try:
        env = read_envelope(mp)
        kid = str(env.get("key_id", ""))
        if not kid.isalnum():
            return "INVALID", "manifest has no valid key_id"
        ok, why = verify_envelope(env, load_public(Paths(root).keys / f"{kid}.pub.pem"))
        return ("VALID" if ok else "INVALID"), why
    except (B1Error, OSError, ValueError) as exc:
        return "ERROR", str(exc)


def show_verification(res: dict) -> None:
    """Render a verify_case result with colour-coded statuses."""
    st.markdown(f"Signature: {badge(res['signature']['status'])} ({res['signature']['reason']}), "
                f"key `{res['signature']['key_id']}`")
    c = res["chain"]
    st.markdown(f"Custody chain: {badge('VALID' if c['ok'] else 'INVALID')}"
                + ("" if c["ok"] else f" at event {c['first_bad_event_id']}: {c['reason']}"))
    for r in res["results"]:
        extra = f" (found as `{r['renamed_to']}`)" if r["renamed_to"] else ""
        st.markdown(f"{badge(r['status'])} {r['detail']}: `{r['evidence_id']}`{extra}")
    st.dataframe(pd.DataFrame(res["results"]))


def case_picker(root, key: str) -> str | None:
    """Select box of known cases; shows an info message and returns None if there are none."""
    cases = case_ids(root)
    if not cases:
        st.info("No evidence registered yet. Use 'Register evidence'.")
        return None
    return st.selectbox("Case", cases, key=key)


def page_dashboard(root, actor):
    """Cases, evidence counts, chain and signature status."""
    cases = case_ids(root)
    chain = chain_status(root)
    a, b, c = st.columns(3)
    a.metric("Cases", len(cases))
    b.metric("Evidence items", len(registry.list_evidence(root)))
    c.metric("Custody events", chain["events"])
    st.markdown(f"Global custody chain: {badge('VALID' if chain['ok'] else 'INVALID')} ({chain['reason']})")
    rows = []
    for cid in cases:
        sig, why = signature_status(root, cid)
        rows.append({"case": cid, "evidence": len(registry.list_evidence(root, cid)), "signature": sig, "detail": why})
    if rows:
        st.dataframe(pd.DataFrame(rows))
        st.caption("Signature status checks the manifest only. Use Verify to hash the evidence files.")


def page_register(root, actor):
    """Upload a file or pick one from the inbox and register it."""
    paths = Paths(root)
    existing = case_ids(root)
    c1, c2 = st.columns(2)
    case_id = c1.text_input("Case ID", value=existing[0] if existing else "CASE1")
    evidence_id = c2.text_input("Evidence ID")
    examiner = st.text_input("Examiner", value=actor)
    source = st.text_input("Source (where the file came from)")
    tz = st.text_input("Time zone", value="UTC")
    notes = st.text_area("Notes")
    mode = st.radio("File", ["Upload", f"Pick from inbox ({paths.inbox})"], horizontal=True)
    upload, picked = None, None
    if mode == "Upload":
        upload = st.file_uploader("Evidence file")
    else:
        paths.inbox.mkdir(parents=True, exist_ok=True)
        files = sorted(p.name for p in paths.inbox.iterdir() if p.is_file())
        picked = st.selectbox("Inbox file", files) if files else None
        if not files:
            st.info("The inbox is empty. Copy a file into it first.")
    if st.button("Register", type="primary"):
        try:
            if upload is not None:
                with tempfile.TemporaryDirectory() as tmp:
                    src = Path(tmp) / Path(upload.name).name
                    src.write_bytes(upload.getbuffer())
                    ev = registry.register(root, case_id, evidence_id, src, examiner, source, tz, notes)
            elif picked:
                ev = registry.register(root, case_id, evidence_id, paths.inbox / picked, examiner, source, tz, notes)
            else:
                raise B1Error("choose a file first")
            st.success(f"Registered {ev.evidence_id}: sha256 `{ev.sha256}`, {ev.byte_size} bytes")
        except (B1Error, OSError) as exc:
            st.error(str(exc))


def page_list(root, actor):
    """Evidence table with an optional case filter."""
    cases = case_ids(root)
    pick = st.selectbox("Case filter", ["(all)"] + cases)
    rows = registry.list_evidence(root, None if pick == "(all)" else pick)
    st.dataframe(pd.DataFrame(rows))
    if not rows:
        st.info("No evidence registered.")


def page_sign(root, actor):
    """Create the signed manifest for a case; offer key generation if no key exists."""
    paths = Paths(root)
    has_key = any(paths.keys.glob("*.key.pem")) if paths.keys.is_dir() else False
    pubs = sorted(p.name.removesuffix(".pub.pem") for p in paths.keys.glob("*.pub.pem")) if paths.keys.is_dir() else []
    st.write("Public key ids: " + (", ".join(f"`{k}`" for k in pubs) or "none"))
    st.caption("The private key stays in the keys folder and is never shown. Set B1_KEY_PASSPHRASE before launch "
               "to encrypt a new key or to unlock an encrypted one.")
    if not has_key and st.button("Generate Ed25519 key pair"):
        try:
            st.success(f"Generated key {generate_keypair(paths.keys)}")
            st.rerun()
        except (B1Error, OSError) as exc:
            st.error(str(exc))
    case_id = case_picker(root, "sign_case")
    if case_id and st.button("Sign manifest", type="primary", disabled=not has_key):
        try:
            out, env = create_manifest(root, case_id, actor)
            st.success(f"Signed manifest written to {out}")
            st.json(env)
        except (B1Error, OSError) as exc:
            st.error(str(exc))


def page_verify(root, actor):
    """Verify originals against the signed manifest."""
    case_id = case_picker(root, "verify_case")
    if case_id and st.button("Verify now", type="primary"):
        try:
            res = verify_case(root, case_id, actor, "ui verification")
            (st.success if res["ok"] else st.error)("All checks passed" if res["ok"] else "Problems found")
            show_verification(res)
        except (B1Error, OSError) as exc:
            st.error(str(exc))


def page_custody(root, actor):
    """Custody log table with chain validity and an evidence filter."""
    chain = chain_status(root)
    st.markdown(f"Chain: {badge('VALID' if chain['ok'] else 'INVALID')} ({chain['reason']})")
    paths = Paths(root)
    if not paths.db.exists():
        st.info("No custody database yet.")
        return
    conn = connect(paths.db)
    try:
        events = list_events(conn)
    finally:
        conn.close()
    ids = sorted({e["evidence_id"] for e in events})
    pick = st.selectbox("Filter by evidence/case id", ["(all)"] + ids)
    st.dataframe(pd.DataFrame([e for e in events if pick in ("(all)", e["evidence_id"])]))


def page_tamper(root, actor):
    """Run the five tamper scenarios on a disposable copy."""
    st.caption("Runs on a temporary copy of the workspace (without private keys). Real evidence is never touched.")
    case_id = case_picker(root, "tamper_case")
    if case_id and st.button("Run tamper demo", type="primary"):
        try:
            rows = run_demo(root, case_id, actor)
        except (B1Error, OSError) as exc:
            st.error(str(exc))
            return
        for r in rows:
            st.markdown(f"{badge(r['status'])} {r['detail']} `{r['scenario']}`: {r['action']} "
                        f"({'detected' if r['detected'] else ':red[NOT DETECTED]'})")
        st.dataframe(pd.DataFrame(rows))


def page_reports(root, actor):
    """Verify, export CSV/JSON/PDF and offer downloads."""
    case_id = case_picker(root, "report_case")
    if case_id and st.button("Verify and export all formats", type="primary"):
        try:
            res = verify_case(root, case_id, actor, "export")
            files = export_all(root, case_id, res, "all", actor)
            st.session_state["exports"] = {p.name: p.read_bytes() for p in files}
        except (B1Error, OSError) as exc:
            st.error(str(exc))
    for name, data in st.session_state.get("exports", {}).items():
        st.download_button(f"Download {name}", data, file_name=name, key=f"dl_{name}")


def page_metrics(root, actor):
    """Show results/metrics.json written by scripts/validate.py."""
    path = Path(st.text_input("Metrics file", value="results/metrics.json"))
    if not path.is_file():
        st.info("No metrics file. Run `python scripts/validate.py` from the repository root.")
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    st.caption(f"b1evidence {data.get('tool_version')}, Python {data.get('python')}, {data.get('platform')}")
    df = pd.DataFrame(data["runs"]).set_index("label")
    st.dataframe(df.T.astype(str))
    st.bar_chart(df[["hash_throughput_mb_s", "verification_mb_s"]])
    st.bar_chart(df[["tamper_attempts", "tamper_detected"]])


def page_operations(root, actor):
    """Audit, backup, key list and the signed Merkle root of a case. Actions follow RBAC when users.json exists."""
    st.subheader("Keys")
    st.json(list_keys(Paths(root).keys))
    st.subheader("Merkle root of the signed manifest")
    case_id = case_picker(root, "ops_case")
    if case_id:
        try:
            m = read_envelope(manifest_path(root, case_id))["manifest"]
            st.code(f"merkle_root:       {m.get('merkle_root', '(older manifest, none)')}\n"
                    f"merkle_leaf_count: {m.get('merkle_leaf_count', '-')}")
        except (B1Error, OSError, KeyError) as exc:
            st.info(f"No readable manifest: {exc}")
    st.subheader("Audit")
    only = st.checkbox("Only the selected case") if case_id else False
    if st.button("Run audit"):
        try:
            rbac.require(root, actor, "audit")
            ok, rep, path = audit(root, [case_id] if only else None, actor, True)
            (st.success if ok else st.error)(f"Audit {'PASS' if ok else 'FAIL'}, report written to {path}")
            st.dataframe(pd.DataFrame([{"case": c["case_id"], "ok": c["ok"], "error": c.get("error", "")} for c in rep["cases"]]))
        except (B1Error, OSError) as exc:
            st.error(str(exc))
    st.subheader("Backup")
    st.caption("Copies the database, manifests and public keys. Private keys and originals are not included.")
    dest = st.text_input("Backup folder (must be new or empty)")
    if st.button("Back up now") and dest:
        try:
            rbac.require(root, actor, "backup")
            st.success(f"Backed up {len(backup(root, dest)['files'])} files to {dest}")
        except (B1Error, OSError) as exc:
            st.error(str(exc))


PAGE_FUNCS = {"Dashboard": page_dashboard, "Register evidence": page_register, "Evidence list": page_list,
              "Sign manifest": page_sign, "Verify": page_verify, "Custody log": page_custody,
              "Tamper demo": page_tamper, "Reports": page_reports, "Validation metrics": page_metrics, "Operations": page_operations}


def main() -> None:
    """Render the sidebar and the selected page."""
    st.set_page_config(page_title="B1 Evidence Integrity", layout="wide")
    st.title("B1: Digital Evidence Integrity and Tamper Detection")
    default_root = os.environ.get("B1_UI_ROOT") or load_config()["default_root"]
    root = st.sidebar.text_input("Workspace root", value=default_root)
    actor = st.sidebar.text_input("Actor / examiner", value="ui")
    page = st.sidebar.radio("Page", PAGES)
    st.sidebar.caption(f"b1evidence {__version__}. Local use only, no authentication.")
    if not actor.strip():
        st.warning("Enter an actor name in the sidebar.")
        return
    try:
        role = rbac.role_of(root, actor.strip()) if rbac.enabled(root) else "RBAC off (unrestricted)"
    except B1Error as exc:
        role = f"error: {exc}"
    st.sidebar.caption(f"Role: {role or 'unknown actor (Operations actions denied)'}")
    st.header(page)
    try:
        PAGE_FUNCS[page](root, actor.strip())
    except (B1Error, OSError, ValueError) as exc:
        st.error(str(exc))


if __name__ == "__main__":
    main()
