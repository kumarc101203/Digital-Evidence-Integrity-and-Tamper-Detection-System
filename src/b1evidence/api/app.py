"""Thin Flask API. Local use only: binds 127.0.0.1, no authentication (see docs/limitations.md)."""
from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify, request

from ..config import B1Error, Paths, check_id
from ..custody.db import connect
from ..custody.ledger import list_events, validate_chain
from ..ingest import registry
from ..report.exporters import build_report
from ..verify.verifier import verify_case

ACTOR = "api"


def create_app(root) -> Flask:
    """Build the Flask app bound to a workspace root."""
    app = Flask(__name__)
    paths = Paths(root)

    @app.errorhandler(B1Error)
    def _b1(exc):
        return jsonify(error=str(exc)), 400

    @app.errorhandler(404)
    def _nf(_):
        return jsonify(error="not found"), 404

    @app.get("/evidence")
    def evidence():
        """GET /evidence: list evidence, optionally filtered by case_id."""
        return jsonify(registry.list_evidence(root, request.args.get("case_id")))

    @app.post("/evidence")
    def register():
        """POST /evidence: register a file from the inbox directory."""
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
        check_id(case_id, "case_id")
        return jsonify(verify_case(root, case_id, ACTOR, "api verification"))

    @app.get("/export/<case_id>")
    def export(case_id):
        """GET /export/<case_id>: verification plus the JSON report."""
        check_id(case_id, "case_id")
        fmt = request.args.get("format", "json")
        if fmt != "json":
            raise B1Error("only format=json is served over the API; use the CLI for csv/pdf files")
        return jsonify(build_report(root, case_id, verify_case(root, case_id, ACTOR, "api export")))

    @app.get("/chain")
    def chain():
        """GET /chain: chain validation result and all custody events."""
        conn = connect(paths.db)
        try:
            ok, bad, why = validate_chain(conn)
            return jsonify(ok=ok, first_bad_event_id=bad, reason=why, events=list_events(conn))
        finally:
            conn.close()

    return app


def run(root, port: int = 5000) -> None:  # pragma: no cover
    """Serve the API on 127.0.0.1 without debug mode."""
    create_app(root).run(host="127.0.0.1", port=port, debug=False)
