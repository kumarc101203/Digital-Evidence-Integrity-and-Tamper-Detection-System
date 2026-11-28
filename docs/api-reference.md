# API reference

Flask app factory: `b1evidence.api.app.create_app(root)`. Start it with `b1 serve --root workspace --port 5000`. It binds to `127.0.0.1` by default and runs without debug mode. Authentication is **off unless you enable it** (see below); with it off the API must not be exposed to a network. Errors are JSON: `{"error": "..."}` with status 400 (invalid input), 401 (authentication required or wrong), 403 (RBAC denied) or 404.

Flask was chosen over FastAPI because the API is small and local; this document replaces generated docs.

| Method and path | Description | Success |
|---|---|---|
| `GET /evidence?case_id=ID` | List evidence (optional filter). | 200, array of evidence objects |
| `POST /evidence` | Register a file from the inbox. JSON body: `case_id`, `evidence_id`, `inbox_file`, `examiner`; optional `source`, `timezone`, `notes`. `inbox_file` must be a plain file name inside `<root>/inbox/`; paths, `..` and absolute paths return 400. | 201, evidence object |
| `GET /verify/<case_id>` | Run verification (actor `api`); returns the result object from the [data dictionary](data-dictionary.md). Appends `VERIFY` events. | 200 |
| `GET /export/<case_id>?format=json[&sign=1]` | Verification plus the full JSON report. Only `json` is served; CSV and PDF are written by the CLI (`b1 export`). With `sign=1` the response gains `report_signature` (Ed25519 over the canonical JSON of the report without that field). | 200 |
| `GET /chain` | Chain validation result and all custody events. | 200 |
| `GET /whoami` | The acting user: `actor`, `role`, `rbac` flag. | 200 |
| `GET /audit/<case_id>` | Runs the audit for one case (records `VERIFY` events) and returns the audit report. Needs the `audit` permission. | 200 |

Example:

```powershell
b1 serve
# in another shell
Invoke-RestMethod http://127.0.0.1:5000/chain
Invoke-RestMethod http://127.0.0.1:5000/verify/DEMO
```

Errors seen in testing: a path in `inbox_file` returns `400 {"error": "inbox_file must be a file name inside the inbox directory"}`; `format=pdf` on `/export/<case>` returns 400; a case with no signed manifest returns 400 (`cannot read manifest`); an unknown route returns `404 {"error": "not found"}`.

`curl` equivalents (Linux/macOS; on Windows use `curl.exe` or `Invoke-RestMethod`):

```bash
curl -s -X POST http://127.0.0.1:5000/evidence -H "Content-Type: application/json" \
  -d '{"case_id":"DEMO","evidence_id":"E03","inbox_file":"s1_02_data.csv","examiner":"alice"}'
curl -s "http://127.0.0.1:5000/evidence?case_id=DEMO"
curl -s http://127.0.0.1:5000/verify/DEMO
curl -s "http://127.0.0.1:5000/export/DEMO?format=json"
curl -s http://127.0.0.1:5000/chain
```

Verified response shapes: `POST /evidence` returns the 13 evidence fields; `GET /verify/<case>` returns `all_match`, `case_id`, `chain`, `ok`, `results`, `signature`; `GET /export/<case>` returns `case_id, chain, custody_events, evidence, generated_utc, limitations, signature, tool_version, verification`; `GET /chain` returns `ok`, `first_bad_event_id`, `reason`, `events`. Full field meanings: [data-dictionary.md](data-dictionary.md). Step-by-step use: [HOW_TO_RUN.md](HOW_TO_RUN.md).

The API cannot create keys or manifests; use the CLI for `keygen` and `manifest`.

## Authentication and roles (0.2.0)

| Setting | Effect |
|---|---|
| `B1_API_TOKEN` set | Every route, including unknown paths, answers `401 {"error": "unauthorized"}` unless the request has `Authorization: Bearer <token>`. The comparison uses `hmac.compare_digest`. |
| `users.json` has `token_sha256` entries | Auth is on as well. A matching token makes that user the actor and gives their role. |
| `B1_API_ROLE` | Role of the `B1_API_TOKEN` token (default `examiner`). The actor is `api`. |
| Neither set | Open, as in 0.1.0. |

RBAC (`users.json` present) is enforced per route with the same permission names as the CLI. A denied route returns `403`. The default `examiner` role has no `audit` permission, so `GET /audit/<case>` returns 403 unless you set `B1_API_ROLE=admin` (or `reviewer`) or use a user token. If RBAC is on and neither a token nor a user named `api` exists, every route returns 403. `b1 serve --host` with a non-loopback address refuses to start without `B1_API_TOKEN` (exit 2).

```bash
export B1_API_TOKEN="<long random value>"
b1 serve
curl -s -H "Authorization: Bearer $B1_API_TOKEN" http://127.0.0.1:5000/whoami
curl -s -H "Authorization: Bearer $B1_API_TOKEN" "http://127.0.0.1:5000/export/DEMO?format=json&sign=1"
curl -s http://127.0.0.1:5000/chain          # 401 without the header
```

A bearer token over plain HTTP is readable on the network. Put the API behind TLS (reverse proxy) before exposing it.
