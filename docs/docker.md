# Docker (optional, not built in this environment)

**The Dockerfile and compose file were written but never built or run here: Docker is not installed on the build machine.** Treat both as untested. If a build fails, open an issue with the error.

## Files

- `Dockerfile`: `python:3.12-slim`, creates user `b1` (uid 1000), `pip install .`, `VOLUME /data`, entrypoint `b1 --root /data`, default command `serve --host 0.0.0.0`.
- `docker-compose.yml`: one service `b1-api`, published only on `127.0.0.1:5000`, named volume `b1-data` mounted at `/data`, and a required `B1_API_TOKEN`.
- `.dockerignore`: keeps `workspace/`, keys, `.git`, `dist/` and virtual environments out of the build context.

## Build and run

```powershell
docker build -t b1evidence:0.2.0 .
$env:B1_API_TOKEN = "<long random value>"
docker compose up
```

The API refuses to bind `0.0.0.0` without `B1_API_TOKEN`, so the compose file fails fast when the variable is missing. Use the API from the host:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/whoami -Headers @{Authorization = "Bearer $env:B1_API_TOKEN"}
```

## Run CLI commands against the volume

```powershell
docker run --rm -v b1-data:/data b1evidence:0.2.0 init
docker run --rm -v b1-data:/data b1evidence:0.2.0 keygen
docker run --rm -v b1-data:/data -v D:\inbox:/in:ro b1evidence:0.2.0 register --case DEMO --id E01 --file /in/file.bin --examiner alice
```

## Notes

- The volume holds the database, manifests, **and the private key**. Protect it like the key itself, and back it up with `b1 backup` plus an OS-level copy of `evidence_original_readonly/`.
- The image installs the package without the `ui` extra, so `b1 ui` is not available in it.
- Put TLS in front of the published port before using it beyond localhost.
