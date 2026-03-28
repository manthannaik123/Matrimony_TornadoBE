"""
handlers/base.py
----------------
BaseHandler shared by every route handler.
Provides:
  - Uniform CORS headers
  - JSON body parsing
  - Bearer-token authentication helpers
"""
from __future__ import annotations
import json

import tornado.web

from models.token import get_user_id_by_token
from models.user  import get_user_by_id
from utils.helpers import err


class BaseHandler(tornado.web.RequestHandler):

    # ── CORS / default headers ────────────────────────────────────────────────

    def set_default_headers(self) -> None:
        self.set_header("Content-Type", "application/json")
        self.set_header("Access-Control-Allow-Origin",  "*")
        self.set_header(
            "Access-Control-Allow-Headers",
            "Content-Type, Authorization",
        )
        self.set_header(
            "Access-Control-Allow-Methods",
            "GET, POST, PUT, DELETE, OPTIONS",
        )

    def options(self, *args, **kwargs) -> None:
        """Handle pre-flight CORS requests."""
        self.set_status(204)
        self.finish()

    # ── Auth ──────────────────────────────────────────────────────────────────

    def get_current_user(self) -> dict | None:           # type: ignore[override]
        auth = self.request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return None
        token   = auth[len("Bearer "):]
        user_id = get_user_id_by_token(token)
        return get_user_by_id(user_id) if user_id else None

    def require_auth(self) -> dict | None:
        """
        Return the current user dict, or write a 401 response and return None.
        Callers must check for None and return immediately.
        """
        user = self.get_current_user()
        if not user:
            err(self, "Authentication required.", 401)
        return user

    # ── Body helpers ──────────────────────────────────────────────────────────

    def parse_json(self) -> dict:
        try:
            return json.loads(self.request.body or "{}")
        except (json.JSONDecodeError, ValueError):
            return {}
