"""
handlers/auth.py
----------------
POST /api/auth/register  – create account + return token
POST /api/auth/login     – verify credentials + return token
POST /api/auth/logout    – invalidate current token
"""
from handlers.base  import BaseHandler
from models.user    import create_user, get_user_by_email, email_exists
from models.token   import create_token, delete_token
from utils.helpers  import ok, err, hash_password, verify_password, is_valid_email, is_valid_password


class RegisterHandler(BaseHandler):

    def post(self) -> None:
        body = self.parse_json()

        name     = (body.get("name")     or "").strip()
        email    = (body.get("email")    or "").strip().lower()
        password =  body.get("password") or ""

        # --- Validation -------------------------------------------------------
        if not name:
            return err(self, "Name is required.")
        if not is_valid_email(email):
            return err(self, "A valid email address is required.")
        if not is_valid_password(password):
            return err(self, "Password must be at least 8 characters long.")
        if email_exists(email):
            return err(self, "An account with this email already exists.", 409)

        user = create_user(name, email, hash_password(password))
        if not user:
            return err(self, "Registration failed. Please try again.", 500)

        token = create_token(user["id"])
        ok(self, {"user": user, "token": token}, status=201)


class LoginHandler(BaseHandler):

    def post(self) -> None:
        body     = self.parse_json()
        email    = (body.get("email")    or "").strip().lower()
        password =  body.get("password") or ""

        if not email or not password:
            return err(self, "Email and password are required.")

        user_row = get_user_by_email(email)
        if not user_row or not verify_password(password, user_row["password"]):
            return err(self, "Invalid email or password.", 401)

        token    = create_token(user_row["id"])
        safe_usr = {k: v for k, v in user_row.items() if k != "password"}
        ok(self, {"user": safe_usr, "token": token})


class LogoutHandler(BaseHandler):

    def post(self) -> None:
        user = self.require_auth()
        if not user:
            return

        token = self.request.headers.get("Authorization", "")[len("Bearer "):]
        delete_token(token)
        ok(self, {"message": "Logged out successfully."})
