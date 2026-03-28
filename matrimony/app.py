"""
app.py
------
Entry point for the Matrimony Platform backend.

Usage:
    python app.py              # default port 8888
    python app.py --port=9000
"""
import tornado.ioloop
import tornado.options
import tornado.web
from tornado.options import define, options

from models.database   import init_db
from handlers.auth     import RegisterHandler, LoginHandler, LogoutHandler
from handlers.profile  import MyProfileHandler, ProfileDetailHandler, ProfileSearchHandler

define("port", default=8888, type=int, help="TCP port to listen on")


def make_app() -> tornado.web.Application:
    return tornado.web.Application(
        [
            # ── Auth ──────────────────────────────────────────────────────────
            (r"/api/auth/register", RegisterHandler),
            (r"/api/auth/login",    LoginHandler),
            (r"/api/auth/logout",   LogoutHandler),

            # ── Profiles ──────────────────────────────────────────────────────
            # NOTE: /search and /me must come before /(\d+) to avoid conflicts.
            (r"/api/profiles/search", ProfileSearchHandler),
            (r"/api/profiles/me",     MyProfileHandler),
            (r"/api/profiles/(\d+)",  ProfileDetailHandler),
            (r"/api/profiles",        MyProfileHandler),
        ],
        debug=False,
    )


if __name__ == "__main__":
    tornado.options.parse_command_line()
    init_db()
    app = make_app()
    app.listen(options.port)
    print(f"🚀  Matrimony backend listening on http://localhost:{options.port}")
    tornado.ioloop.IOLoop.current().start()
