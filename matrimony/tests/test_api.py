"""
tests/test_api.py
-----------------
Integration tests for all Matrimony API endpoints.

Run:
    python -m pytest tests/ -v
"""
import json
import os
import sys

# ── bootstrap ─────────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DB_PATH"] = ":memory:"          # isolated in-memory DB per session

import pytest
import tornado.testing

from models.database import init_db
from app import make_app


# ── fixtures / base ───────────────────────────────────────────────────────────

class ApiTestCase(tornado.testing.AsyncHTTPTestCase):

    def get_app(self):
        init_db()
        return make_app()

    # ── low-level helpers ─────────────────────────────────────────────────────

    def _req(self, method, path, body=None, token=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        kwargs = dict(
            method=method,
            headers=headers,
            allow_nonstandard_methods=True,
        )
        if body is not None:
            kwargs["body"] = json.dumps(body)
        elif method in ("POST", "PUT", "DELETE"):
            kwargs["body"] = ""
        return self.fetch(path, **kwargs)

    def _json(self, resp):
        return json.loads(resp.body)

    # ── domain helpers ────────────────────────────────────────────────────────

    def _register(self, suffix="", **extra):
        payload = {
            "name":     f"User{suffix}",
            "email":    f"user{suffix}@test.com",
            "password": "testpass1",
            **extra,
        }
        return self._req("POST", "/api/auth/register", payload)

    def _login(self, suffix="", password="testpass1"):
        return self._req(
            "POST", "/api/auth/login",
            {"email": f"user{suffix}@test.com", "password": password},
        )

    def _token(self, suffix=""):
        """Register (if needed) and return a valid token."""
        self._register(suffix)
        resp = self._login(suffix)
        return self._json(resp)["data"]["token"]

    def _create_profile(self, token, **fields):
        payload = {"age": 27, "gender": "Male", "religion": "Hindu",
                   "city": "Mumbai", **fields}
        return self._req("POST", "/api/profiles", payload, token=token)


# ══════════════════════════════════════════════════════════════════════════════
# Auth
# ══════════════════════════════════════════════════════════════════════════════

class TestRegister(ApiTestCase):

    def test_success_returns_201_and_token(self):
        resp = self._register("r1")
        assert resp.code == 201
        data = self._json(resp)["data"]
        assert "token" in data
        assert data["user"]["email"] == "userr1@test.com"

    def test_duplicate_email_returns_409(self):
        self._register("r2")
        resp = self._register("r2")
        assert resp.code == 409

    def test_invalid_email_returns_400(self):
        resp = self._req("POST", "/api/auth/register",
                         {"name": "X", "email": "bad-email", "password": "pass1234"})
        assert resp.code == 400

    def test_short_password_returns_400(self):
        resp = self._req("POST", "/api/auth/register",
                         {"name": "X", "email": "x@y.com", "password": "short"})
        assert resp.code == 400

    def test_missing_name_returns_400(self):
        resp = self._req("POST", "/api/auth/register",
                         {"email": "x@y.com", "password": "pass1234"})
        assert resp.code == 400


class TestLogin(ApiTestCase):

    def test_success_returns_token(self):
        self._register("l1")
        resp = self._login("l1")
        assert resp.code == 200
        assert "token" in self._json(resp)["data"]

    def test_wrong_password_returns_401(self):
        self._register("l2")
        resp = self._req("POST", "/api/auth/login",
                         {"email": "userl2@test.com", "password": "wrongpass"})
        assert resp.code == 401

    def test_unknown_email_returns_401(self):
        resp = self._req("POST", "/api/auth/login",
                         {"email": "nobody@x.com", "password": "pass1234"})
        assert resp.code == 401

    def test_missing_fields_returns_400(self):
        resp = self._req("POST", "/api/auth/login", {})
        assert resp.code == 400


class TestLogout(ApiTestCase):

    def test_logout_success(self):
        token = self._token("lo1")
        resp  = self._req("POST", "/api/auth/logout", token=token)
        assert resp.code == 200

    def test_logout_without_token_returns_401(self):
        resp = self._req("POST", "/api/auth/logout")
        assert resp.code == 401


# ══════════════════════════════════════════════════════════════════════════════
# Profiles
# ══════════════════════════════════════════════════════════════════════════════

class TestCreateProfile(ApiTestCase):

    def test_create_returns_201(self):
        token = self._token("cp1")
        resp  = self._create_profile(token)
        assert resp.code == 201
        data = self._json(resp)["data"]
        assert data["city"] == "Mumbai"

    def test_duplicate_create_returns_409(self):
        token = self._token("cp2")
        self._create_profile(token)
        resp = self._create_profile(token)
        assert resp.code == 409

    def test_unauthenticated_returns_401(self):
        resp = self._req("POST", "/api/profiles", {"age": 25})
        assert resp.code == 401


class TestGetMyProfile(ApiTestCase):

    def test_get_own_profile(self):
        token = self._token("gp1")
        self._create_profile(token, city="Delhi")
        resp = self._req("GET", "/api/profiles/me", token=token)
        assert resp.code == 200
        assert self._json(resp)["data"]["city"] == "Delhi"

    def test_no_profile_returns_404(self):
        token = self._token("gp2")
        resp  = self._req("GET", "/api/profiles/me", token=token)
        assert resp.code == 404


class TestUpdateProfile(ApiTestCase):

    def test_partial_update(self):
        token = self._token("up1")
        self._create_profile(token, city="Pune")
        resp = self._req("PUT", "/api/profiles", {"city": "Hyderabad"}, token=token)
        assert resp.code == 200
        assert self._json(resp)["data"]["city"] == "Hyderabad"

    def test_update_without_profile_returns_404(self):
        token = self._token("up2")
        resp  = self._req("PUT", "/api/profiles", {"city": "X"}, token=token)
        assert resp.code == 404


class TestDeleteProfile(ApiTestCase):

    def test_delete_success(self):
        token = self._token("dp1")
        self._create_profile(token)
        resp = self._req("DELETE", "/api/profiles", token=token)
        assert resp.code == 200
        # profile must be gone
        get_resp = self._req("GET", "/api/profiles/me", token=token)
        assert get_resp.code == 404

    def test_delete_nonexistent_returns_404(self):
        token = self._token("dp2")
        resp  = self._req("DELETE", "/api/profiles", token=token)
        assert resp.code == 404


class TestProfileDetail(ApiTestCase):

    def test_fetch_by_id(self):
        token = self._token("pd1")
        cr    = self._create_profile(token)
        pid   = self._json(cr)["data"]["id"]

        token2 = self._token("pd2")
        resp   = self._req("GET", f"/api/profiles/{pid}", token=token2)
        assert resp.code == 200
        assert self._json(resp)["data"]["id"] == pid

    def test_invalid_id_returns_400(self):
        token = self._token("pd3")
        resp  = self._req("GET", "/api/profiles/abc", token=token)
        assert resp.code in (400, 404)

    def test_missing_id_returns_404(self):
        token = self._token("pd4")
        resp  = self._req("GET", "/api/profiles/99999", token=token)
        assert resp.code == 404


class TestProfileSearch(ApiTestCase):

    def _seed(self):
        """Create two profiles with distinct attributes."""
        t1 = self._token("s1")
        self._create_profile(t1, age=25, city="Chennai",   religion="Christian")
        t2 = self._token("s2")
        self._create_profile(t2, age=35, city="Bengaluru", religion="Hindu")
        return t1, t2

    def test_search_no_filter_returns_all(self):
        t1, t2 = self._seed()
        resp = self._req("GET", "/api/profiles/search", token=t1)
        assert resp.code == 200
        assert self._json(resp)["data"]["count"] >= 2

    def test_filter_by_city(self):
        t1, _ = self._seed()
        resp   = self._req("GET", "/api/profiles/search?city=Chennai", token=t1)
        assert resp.code == 200
        results = self._json(resp)["data"]["results"]
        assert all(r["city"] == "Chennai" for r in results)

    def test_filter_by_religion(self):
        t1, _ = self._seed()
        resp   = self._req("GET", "/api/profiles/search?religion=Hindu", token=t1)
        results = self._json(resp)["data"]["results"]
        assert all(r["religion"] == "Hindu" for r in results)

    def test_filter_age_range(self):
        t1, _ = self._seed()
        resp   = self._req("GET", "/api/profiles/search?min_age=30&max_age=40", token=t1)
        results = self._json(resp)["data"]["results"]
        assert all(30 <= r["age"] <= 40 for r in results)

    def test_invalid_age_range_returns_400(self):
        t1, _ = self._seed()
        resp   = self._req("GET", "/api/profiles/search?min_age=50&max_age=20", token=t1)
        assert resp.code == 400

    def test_search_unauthenticated_returns_401(self):
        resp = self._req("GET", "/api/profiles/search")
        assert resp.code == 401
