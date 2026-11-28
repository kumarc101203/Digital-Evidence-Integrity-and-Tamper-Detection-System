"""Thin Flask API. Local use only: binds 127.0.0.1. Unauthenticated unless B1_API_TOKEN is set or users.json has
token hashes (then every path needs `Authorization: Bearer <token>`). See docs/limitations.md."""
from __future__ import annotations

import base64
import hmac
import os

from flask import Flask, g, jsonify, request

from .. import rbac
from ..config import B1Error, Paths, check_id
from ..custody.db import connect
from ..custody.ledger import list_events, validate_chain
from ..ingest import registry
from ..manifest.canonical import canonical_bytes
from ..manifest.keys import load_private
from ..ops.audit import audit
from ..report.exporters import build_report
from ..verify.verifier import verify_case

ACTOR = "api"  # actor used when no token identifies a user


def create_app(root) -> Flask:
    """Build the Flask app bound to a workspace root."""
    app = Flask(__name__)
    paths = Paths(root)

    @app.before_request
    def _auth():
        """Default deny when auth is on (B1_API_TOKEN set or users.json has token hashes); sets g.actor and g.role."""
        g.actor, g.role = ACTOR, None
        env_token = os.environ.get("B1_API_TOKEN")
        if not env_token and not rbac.has_tokens(root):
            return None
        auth = request.headers.get("Authorization", "")
        presented = auth[7:] if auth.startswith("Bearer ") else ""
        user = rbac.user_for_token(root, presented) if presented else None
        if user:
            g.actor, g.role = user
        elif env_token and presented and hmac.compare_digest(presented.encode(), env_token.encode()):
            g.role = os.environ.get("B1_API_ROLE", "examiner")
        else:
            return jsonify(error="unauthorized"), 401
        return None

    def _need(permission):
        """403 unless the resolved role (token) or users.json (no token) grants the permission."""
        if g.role is None:
            rbac.require(root, g.actor, permission)
        elif not rbac.role_allows(g.role, permission):
            raise rbac.Forbidden(f"access denied: role {g.role!r} may not use {permission!r}")

    @app.errorhandler(rbac.Forbidden)
    def _forbidden(exc):
        return jsonify(error=str(exc)), 403

    @app.errorhandler(B1Error)
    def _b1(exc):
        return jsonify(error=str(exc)), 400

    @app.errorhandler(404)
    def _nf(_):
        return jsonify(error="not found"), 404

    @app.get("/evidence")
    def evidence():
        """GET /evidence: list evidence, optionally filtered by case_id."""
        _need("list")
        return jsonify(registry.list_evidence(root, request.args.get("case_id")))

    @app.post("/evidence")
    def register():
        """POST /evidence: register a file from the inbox directory."""
        _need("register")
        b = request.get_json(silent=True) or {}
        for k in ("case_id", "evidence_id", "inbox_file", "examiner"):
            if not isinstance(b.get(k), str) or not b[k]:
                raise B1Error(f"missing field: {k}")
        paths.inbox.mkdir(parents=True, exist_ok=True)
        inbox = paths.inbox.resolve()
        src = (inbox / b["inbox_file"]).resolve()
        if inbox not in src.parents:  # blocks ../ traversal and absolute paths
            raise B1Error("inbox_file must be a file name inside the inbox directory")
        ev = registry.register(root, b["case_id"], b["evidence_id"], src, b["examiner"], b.get("source", ""),
                               b.get("timezone", "UTC"), b.get("notes", ""))
        return jsonify(ev.to_dict()), 201

    @app.get("/verify/<case_id>")
    def verify(case_id):
        """GET /verify/<case_id>: verify against the signed manifest."""
        _need("verify")
        check_id(case_id, "case_id")
        return jsonify(verify_case(root, case_id, g.actor, "api verification"))

    @app.get("/export/<case_id>")
    def export(case_id):
        """GET /export/<case_id>: verification plus the JSON report."""
        _need("export")
        check_id(case_id, "case_id")
        fmt = request.args.get("format", "json")
        if fmt != "json":
            raise B1Error("only format=json is served over the API; use the CLI for csv/pdf files")
        report = build_report(root, case_id, verify_case(root, case_id, g.actor, "api export"))
        if request.args.get("sign") == "1":
            priv, kid = load_private(paths.keys)
            report["report_signature"] = {"key_id": kid, "algorithm": "Ed25519", "signed_over": "canonical JSON of this report without report_signature",
                                          "signature_b64": base64.b64encode(priv.sign(canonical_bytes(report))).decode("ascii")}
        return jsonify(report)

    @app.get("/chain")
    def chain():
        """GET /chain: chain validation result and all custody events."""
        _need("chain-check")
        conn = connect(paths.db)
        try:
            ok, bad, why = validate_chain(conn)
            return jsonify(ok=ok, first_bad_event_id=bad, reason=why, events=list_events(conn))
        finally:
            conn.close()

    @app.get("/whoami")
    def whoami():
        """GET /whoami: actor and role resolved for this request (role is null when unrestricted)."""
        return jsonify(actor=g.actor, role=g.role or rbac.role_of(root, g.actor), rbac=rbac.enabled(root),
                       auth=bool(os.environ.get("B1_API_TOKEN")) or rbac.has_tokens(root))

    @app.get("/audit/<case_id>")
    def audit_case(case_id):
        """GET /audit/<case_id>: verify the case and return the audit report (also written to reports/)."""
        _need("audit")
        check_id(case_id, "case_id")
        return jsonify(audit(root, [case_id], g.actor, True)[1])

    return app


def run(root, port: int = 5000, host: str = "127.0.0.1") -> None:  # pragma: no cover
    """Serve the API without debug mode (host defaults to loopback)."""
    create_app(root).run(host=host, port=port, debug=False)
