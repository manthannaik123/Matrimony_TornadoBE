"""
handlers/profile.py
-------------------
Profile routes:

  POST   /api/profiles          – create profile for current user
  GET    /api/profiles/me       – get current user's profile
  PUT    /api/profiles          – update current user's profile (partial OK)
  DELETE /api/profiles          – delete current user's profile

  GET    /api/profiles/search   – search with age / city / religion filters
  GET    /api/profiles/<id>     – fetch any profile by its numeric profile id
"""
from handlers.base   import BaseHandler
from models.profile  import (
    create_profile,
    get_profile_by_user_id,
    get_profile_by_id,
    update_profile,
    delete_profile,
    search_profiles,
)
from utils.helpers import ok, err


class MyProfileHandler(BaseHandler):
    """Manage the authenticated user's own profile."""

    def get(self) -> None:
        user = self.require_auth()
        if not user:
            return

        profile = get_profile_by_user_id(user["id"])
        if not profile:
            return err(self, "Profile not found. Create one with POST /api/profiles.", 404)
        ok(self, profile)

    def post(self) -> None:
        user = self.require_auth()
        if not user:
            return

        if get_profile_by_user_id(user["id"]):
            return err(self, "Profile already exists. Use PUT to update it.", 409)

        profile = create_profile(user["id"], self.parse_json())
        if not profile:
            return err(self, "Could not create profile.", 500)
        ok(self, profile, status=201)

    def put(self) -> None:
        user = self.require_auth()
        if not user:
            return

        if not get_profile_by_user_id(user["id"]):
            return err(self, "Profile not found. Create one with POST /api/profiles.", 404)

        profile = update_profile(user["id"], self.parse_json())
        ok(self, profile)

    def delete(self) -> None:
        user = self.require_auth()
        if not user:
            return

        if not delete_profile(user["id"]):
            return err(self, "Profile not found.", 404)
        ok(self, {"message": "Profile deleted successfully."})


class ProfileDetailHandler(BaseHandler):
    """GET /api/profiles/<profile_id> – public profile lookup."""

    def get(self, profile_id: str) -> None:
        user = self.require_auth()
        if not user:
            return

        try:
            pid = int(profile_id)
        except ValueError:
            return err(self, "Profile ID must be a positive integer.")

        profile = get_profile_by_id(pid)
        if not profile:
            return err(self, "Profile not found.", 404)
        ok(self, profile)


class ProfileSearchHandler(BaseHandler):
    """
    GET /api/profiles/search
    Query params: min_age, max_age, city, religion, limit (max 100), offset
    """

    def get(self) -> None:
        user = self.require_auth()
        if not user:
            return

        def _int(key: str) -> int | None:
            v = self.get_argument(key, None)
            if v is None:
                return None
            try:
                return int(v)
            except ValueError:
                return None

        min_age  = _int("min_age")
        max_age  = _int("max_age")
        city     = self.get_argument("city",     None) or None
        religion = self.get_argument("religion", None) or None
        limit    = min(_int("limit")  or 20, 100)
        offset   = max(_int("offset") or 0,  0)

        if min_age is not None and max_age is not None and min_age > max_age:
            return err(self, "min_age cannot be greater than max_age.")

        profiles = search_profiles(
            min_age=min_age,
            max_age=max_age,
            city=city,
            religion=religion,
            limit=limit,
            offset=offset,
        )
        ok(self, {"results": profiles, "count": len(profiles), "offset": offset})
