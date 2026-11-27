# API reference

Flask app factory: `b1evidence.api.app.create_app(root)`. Start it with `b1 serve --root workspace --port 5000`. It binds to `127.0.0.1`, runs without debug mode and has **no authentication**, so it must not be exposed to a network. Errors are JSON: `{"error": "..."}` with status 400 (invalid input) or 404.

Flask was chosen over FastAPI because the API is small and local; this document replaces generated docs.

| Method and path | Description | Success |
|---|---|---|
| `GET /evidence?case_id=ID` | List evidence (optional filter). | 200, array of evidence objects |
| `POST /evidence` | Register a file from the inbox. JSON body: `case_id`, `evidence_id`, `inbox_file`, `examiner`; optional `source`, `timezone`, `notes`. `inbox_file` must be a plain file name inside `<root>/inbox/`; paths, `..` and absolute paths return 400. | 201, evidence object |
| `GET /verify/<case_id>` | Run verification (actor `api`); returns the result object from the [data dictionary](data-dictionary.md). Appends `VERIFY` events. | 200 |
| `GET /export/<case_id>?format=json` | Verification plus the full JSON report. Only `json` is served; CSV and PDF are written by the CLI (`b1 export`). | 200 |
| `GET /chain` | Chain validation result and all custody events. | 200 |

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
