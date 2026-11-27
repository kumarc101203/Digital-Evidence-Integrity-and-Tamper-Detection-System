# Contributing

1. Create a virtual environment and install: `pip install -e ".[dev]"` (see docs/setup-guide.md).
2. Run `pytest` and `python scripts\validate.py` before opening a pull request; both must pass.
3. Keep changes small, add or update tests for behaviour changes, and update the matching document under `docs/` and `CHANGELOG.md`.
4. Use conventional commit messages (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
5. Never commit private keys, `workspace/`, `corpus/`, databases, real evidence or restricted data. Do not add `*.pem` other than a demo public key.
6. SQL must use bound parameters; validate input at trust boundaries.
7. Start from [docs/README.md](docs/README.md) (documentation index) and [docs/modules.md](docs/modules.md) (module reference). New public functions need a docstring.
