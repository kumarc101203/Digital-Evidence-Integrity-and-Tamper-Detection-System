"""Opt-in role-based access control backed by <root>/users.json (actor -> role, optional token_sha256).

No users.json means RBAC is off and nothing is restricted. On the CLI the actor is declared text (--actor or
B1_ACTOR), so this is authorisation of a declared name, not authentication. Real binding comes from API tokens.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path

from .config import B1Error, check_id

ROLES = ("examiner", "reviewer", "admin")
_EXAMINER = {"register", "copy", "manifest", "verify", "export", "tamper-demo", "hash", "list", "chain-check",
             "verify-timestamp", "verify-report", "merkle-proof"}
_REVIEWER = {"list", "verify", "export", "chain-check", "merkle-proof", "audit", "verify-timestamp", "verify-report"}
PERMISSIONS = {"examiner": _EXAMINER, "reviewer": _REVIEWER, "admin": None}  # None = every permission


class Forbidden(B1Error):
    """The actor is unknown or its role lacks the permission (API 403)."""


def users_path(root) -> Path:
    """Location of the users file for a root."""
    return Path(root) / "users.json"


def load_users(root) -> dict:
    """Return {name: {"role": ..., "token_sha256": optional}}; {} when the file is absent. Malformed file raises."""
    p = users_path(root)
    if not p.is_file():
        return {}
    try:
        users = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(users, dict) or any(not isinstance(v, dict) or v.get("role") not in ROLES for v in users.values()):
            raise ValueError("expected {name: {role: examiner|reviewer|admin}}")
    except (OSError, ValueError) as exc:  # fail closed: a damaged file must not switch RBAC off
        raise B1Error(f"cannot read {p}: {exc}") from exc
    return users


def enabled(root) -> bool:
    """True when users.json exists."""
    return users_path(root).is_file()


def role_allows(role: str | None, permission: str) -> bool:
    """True if the role grants the permission."""
    if role not in PERMISSIONS:
        return False
    allowed = PERMISSIONS[role]
    return allowed is None or permission in allowed


def role_of(root, actor: str | None) -> str | None:
    """Role of the actor, or None when unknown."""
    return load_users(root).get(actor or "", {}).get("role")


def require(root, actor: str | None, permission: str) -> None:
    """No-op when RBAC is off. Otherwise raise Forbidden unless the actor's role grants the permission."""
    if not enabled(root):
        return
    role = role_of(root, actor)
    if role is None:
        raise Forbidden(f"access denied: unknown actor {actor!r} (RBAC is on; set B1_ACTOR or --actor to a listed user)")
    if not role_allows(role, permission):
        raise Forbidden(f"access denied: role {role!r} may not use {permission!r}")


def hash_token(token: str) -> str:
    """SHA-256 hex digest of an API token; only this is stored."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def user_for_token(root, token: str) -> tuple[str, str] | None:
    """(name, role) of the user whose stored token hash matches, else None."""
    digest = hash_token(token)
    found = None
    for name, u in load_users(root).items():  # no early exit: constant work per request
        if u.get("token_sha256") and hmac.compare_digest(u["token_sha256"], digest):
            found = (name, u["role"])
    return found


def has_tokens(root) -> bool:
    """True if any user has a stored token hash."""
    return any(u.get("token_sha256") for u in load_users(root).values())


def _save(root, users: dict) -> None:
    p = users_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(users, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, p)  # atomic


def add_user(root, name: str, role: str, token: str | None = None) -> None:
    """Add or replace a user. The first user must be an admin (this turns RBAC on)."""
    check_id(name, "user name")
    if role not in ROLES:
        raise B1Error(f"invalid role: choose one of {', '.join(ROLES)}")
    users = load_users(root)
    if not users and role != "admin":
        raise B1Error("the first user must have role admin")
    if users.get(name, {}).get("role") == "admin" and role != "admin" and _admins(users) == {name}:
        raise B1Error("cannot demote the last admin")
    users[name] = {"role": role, **({"token_sha256": hash_token(token)} if token else {})}
    _save(root, users)


def remove_user(root, name: str) -> None:
    """Remove a user; the last admin cannot be removed."""
    users = load_users(root)
    if name not in users:
        raise B1Error(f"no such user: {name}")
    if _admins(users) == {name}:
        raise B1Error("cannot remove the last admin")
    del users[name]
    _save(root, users)


def _admins(users: dict) -> set:
    return {n for n, u in users.items() if u["role"] == "admin"}


def list_users(root) -> list[dict]:
    """[{name, role, has_token}] without any token material."""
    return [{"name": n, "role": u["role"], "has_token": bool(u.get("token_sha256"))}
            for n, u in sorted(load_users(root).items())]
