"""
utils/helpers.py
----------------
Password hashing, input validation, and uniform JSON response helpers.
"""
from __future__ import annotations
import hashlib
import hmac
import json
import os
import re

import tornado.web

# ── Password ──────────────────────────────────────────────────────────────────

_ITERATIONS = 260_000
_SALT_BYTES  = 32


def hash_password(password: str) -> str:
    """Return ``salt$digest`` using PBKDF2-HMAC-SHA256."""
    salt   = os.urandom(_SALT_BYTES).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), _ITERATIONS
    )
    return f"{salt}${digest.hex()}"


def verify_password(plain: str, stored: str) -> bool:
    """Constant-time password verification."""
    try:
        salt, digest_hex = stored.split("$", 1)
    except ValueError:
        return False
    new_digest = hashlib.pbkdf2_hmac(
        "sha256", plain.encode(), salt.encode(), _ITERATIONS
    )
    return hmac.compare_digest(new_digest.hex(), digest_hex)


# ── Validation ────────────────────────────────────────────────────────────────

_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def is_valid_email(email: str) -> bool:
    return bool(_EMAIL_RE.match(email))


def is_valid_password(password: str) -> bool:
    return isinstance(password, str) and len(password) >= 8


# ── JSON response helpers ─────────────────────────────────────────────────────

def ok(
    handler: tornado.web.RequestHandler,
    data: dict | list,
    status: int = 200,
) -> None:
    handler.set_status(status)
    handler.set_header("Content-Type", "application/json")
    handler.finish(json.dumps({"success": True, "data": data}))


def err(
    handler: tornado.web.RequestHandler,
    message: str,
    status: int = 400,
) -> None:
    handler.set_status(status)
    handler.set_header("Content-Type", "application/json")
    handler.finish(json.dumps({"success": False, "error": message}))
