"""
models/user.py
--------------
CRUD helpers for the `users` table.
"""
from __future__ import annotations
from models.database import get_connection


# ── helpers ───────────────────────────────────────────────────────────────────

def _safe(row) -> dict | None:
    """Return a dict without the password field."""
    if row is None:
        return None
    d = dict(row)
    d.pop("password", None)
    return d


# ── public API ────────────────────────────────────────────────────────────────

def create_user(name: str, email: str, hashed_password: str) -> dict | None:
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
            (name, email, hashed_password),
        )
        conn.commit()
        return get_user_by_id(cur.lastrowid)
    except Exception:
        return None
    finally:
        conn.close()


def get_user_by_id(user_id: int) -> dict | None:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id, name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_user_by_email(email: str) -> dict | None:
    """Returns the full row including the hashed password (for auth only)."""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def email_exists(email: str) -> bool:
    return get_user_by_email(email) is not None
