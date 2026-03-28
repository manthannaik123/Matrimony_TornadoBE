"""
models/profile.py
-----------------
CRUD helpers and search logic for the `profiles` table.
"""
from __future__ import annotations
from models.database import get_connection

# Only these columns may be set/updated through the API.
ALLOWED_FIELDS = frozenset(
    {"age", "gender", "religion", "city", "bio", "education", "occupation"}
)

_JOIN = """
    SELECT p.*, u.name, u.email
    FROM   profiles p
    JOIN   users    u ON u.id = p.user_id
"""


def create_profile(user_id: int, data: dict) -> dict | None:
    fields = {k: v for k, v in data.items() if k in ALLOWED_FIELDS}
    if not fields:
        fields = {}                        # allow empty profile creation
    cols   = ", ".join(fields.keys())
    marks  = ", ".join(["?"] * len(fields))
    vals   = list(fields.values())

    col_part = f", {cols}" if cols else ""
    val_part = f", {marks}" if marks else ""

    conn = get_connection()
    try:
        conn.execute(
            f"INSERT INTO profiles (user_id{col_part}) VALUES (?{val_part})",
            [user_id] + vals,
        )
        conn.commit()
        return get_profile_by_user_id(user_id)
    except Exception:
        return None
    finally:
        conn.close()


def get_profile_by_user_id(user_id: int) -> dict | None:
    conn = get_connection()
    try:
        row = conn.execute(
            f"{_JOIN} WHERE p.user_id = ?", (user_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_profile_by_id(profile_id: int) -> dict | None:
    conn = get_connection()
    try:
        row = conn.execute(
            f"{_JOIN} WHERE p.id = ?", (profile_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def update_profile(user_id: int, data: dict) -> dict | None:
    fields = {k: v for k, v in data.items() if k in ALLOWED_FIELDS}
    if not fields:
        return get_profile_by_user_id(user_id)   # nothing to change

    set_clause = ", ".join(f"{k} = ?" for k in fields)
    vals = list(fields.values()) + [user_id]

    conn = get_connection()
    try:
        conn.execute(
            f"UPDATE profiles SET {set_clause}, updated_at = datetime('now') "
            f"WHERE user_id = ?",
            vals,
        )
        conn.commit()
        return get_profile_by_user_id(user_id)
    finally:
        conn.close()


def delete_profile(user_id: int) -> bool:
    conn = get_connection()
    try:
        cur = conn.execute("DELETE FROM profiles WHERE user_id = ?", (user_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def search_profiles(
    *,
    min_age: int | None  = None,
    max_age: int | None  = None,
    city: str | None     = None,
    religion: str | None = None,
    limit: int           = 20,
    offset: int          = 0,
) -> list[dict]:
    conditions: list[str] = []
    params: list           = []

    if min_age is not None:
        conditions.append("p.age >= ?");  params.append(min_age)
    if max_age is not None:
        conditions.append("p.age <= ?");  params.append(max_age)
    if city:
        conditions.append("LOWER(p.city) = LOWER(?)");  params.append(city)
    if religion:
        conditions.append("LOWER(p.religion) = LOWER(?)");  params.append(religion)

    where  = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    params += [limit, offset]

    conn = get_connection()
    try:
        rows = conn.execute(
            f"{_JOIN} {where} ORDER BY p.updated_at DESC LIMIT ? OFFSET ?",
            params,
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
