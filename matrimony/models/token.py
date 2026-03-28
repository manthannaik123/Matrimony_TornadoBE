"""
models/token.py
---------------
CRUD helpers for the `tokens` table.
Tokens are random 64-char hex strings generated with secrets.token_hex(32).
"""
from __future__ import annotations
import secrets
from models.database import get_connection


def create_token(user_id: int) -> str:
    token = secrets.token_hex(32)          # 256 bits of entropy
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO tokens (user_id, token) VALUES (?, ?)",
            (user_id, token),
        )
        conn.commit()
        return token
    finally:
        conn.close()


def get_user_id_by_token(token: str) -> int | None:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT user_id FROM tokens WHERE token = ?", (token,)
        ).fetchone()
        return row["user_id"] if row else None
    finally:
        conn.close()


def delete_token(token: str) -> bool:
    conn = get_connection()
    try:
        cur = conn.execute("DELETE FROM tokens WHERE token = ?", (token,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()
