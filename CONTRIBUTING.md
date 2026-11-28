# Contributing

1. Create a virtual environment and install: `pip install -e ".[dev,ui]"` (see docs/setup-guide.md). Optionally `pip install pre-commit && pre-commit install` for the secrets scan and private-key guard.
2. Run `pytest`, `python scripts\validate.py` and `python scripts\check_docs.py` before opening a pull request; all three must pass. CI (`.github/workflows/ci.yml`) runs the same on Ubuntu and Windows with Python 3.11 and 3.12, plus a docs job.
3. Keep changes small, add or update tests for behaviour changes, and update the matching document under `docs/` and `CHANGELOG.md`.
4. Use conventional commit messages (`feat:`, `fix:`, `docs:`, `test:`, `chore:`, `ci:`). Push with plain `git push`; no force pushes or history rewrites. Fill in the pull request template.
5. Never commit private keys, `workspace/`, `corpus/`, databases, real evidence or restricted data. Do not add `*.pem` other than a demo public key.
6. SQL must use bound parameters; validate input at trust boundaries.
7. Start from [docs/README.md](docs/README.md) (documentation index) and [docs/modules.md](docs/modules.md) (module reference). New public functions need a docstring.
