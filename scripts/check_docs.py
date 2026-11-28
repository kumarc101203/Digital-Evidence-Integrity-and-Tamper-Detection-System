"""Docs link checker. Fails on a missing relative markdown link, a missing backticked repo path, or a
`b1 <subcommand>` in a code block or inline code that is not a subcommand of the real CLI parser.
Usage: python scripts/check_docs.py   (exit 0 = clean)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from b1evidence.cli import _parser  # noqa: E402

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
TICK = re.compile(r"`([^`\n]+)`")
FENCE = re.compile(r"```.*?```", re.S)
CMD = re.compile(r"^(?:PS> |\$ )?b1 (?:--\S+(?: \S+)? )*([a-z][a-z0-9-]*)")
# first path segments that mark a backticked token as a repo path (runtime dirs are git-ignored, so skipped)
REPO_DIRS = {"src", "docs", "scripts", "tests", "samples", "results", "configs", "data", ".github", "notebooks"}
ROOT_FILES = {"README.md", "LICENSE", "CHANGELOG.md", "CONTRIBUTING.md", "pyproject.toml", "CITATION.cff", "Dockerfile",
              "docker-compose.yml", ".pre-commit-config.yaml", "SECURITY.md", "CODE_OF_CONDUCT.md"}


def is_repo_path(t: str) -> bool:
    """True if a backticked token names a path that must exist in the repo."""
    if not re.fullmatch(r"[\w./-]+", t) or "*" in t:
        return False
    top = t.split("/")[0]
    if top == "src":  # the PDF's generic src/ names are discussed in docs and do not exist here
        return t.startswith("src/b1evidence")
    return top in REPO_DIRS or t in ROOT_FILES


def main() -> int:
    """Check every markdown file; print each problem; return the exit code."""
    subs = set(_parser()._subparsers._group_actions[0].choices)
    bad = []
    for f in [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]:
        rel = f.relative_to(ROOT)
        text = f.read_text(encoding="utf-8")
        prose = FENCE.sub("", text)
        for m in LINK.finditer(prose):
            t = m.group(1).split("#")[0]
            if t and not re.match(r"[a-z]+:", t) and not (f.parent / t).exists():
                bad.append(f"{rel}: broken link {m.group(1)}")
        for m in TICK.finditer(prose):
            t = m.group(1).strip()
            if is_repo_path(t) and not ((ROOT / t).exists() or (f.parent / t).exists()):
                bad.append(f"{rel}: missing path `{t}`")
        lines = [ln.strip() for blk in FENCE.findall(text) for ln in blk.splitlines()]
        lines += [m.group(1).strip() for m in TICK.finditer(prose)]
        for ln in lines:
            m = CMD.match(ln)
            if m and m.group(1) not in subs:
                bad.append(f"{rel}: unknown command `b1 {m.group(1)}`")
    print("\n".join(sorted(set(bad))) or "docs OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
