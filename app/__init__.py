import secrets
from datetime import timedelta

from flask import Flask, redirect, url_for
from flask_wtf import CSRFProtect

from . import auth, config, db
from .routes import backup, export, games, records, registration, teams, tiesheet


def create_app(online=False):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = secrets.token_hex(32)
    app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
    CSRFProtect(app)
    if online:
        if not config.PASSWORD_FILE.exists():  # never go online without a password
            raise RuntimeError("Run set_password.py first.")
        if not config.SECRET_FILE.exists():
            config.SECRET_FILE.write_text(secrets.token_hex(32))
        app.config.update(
            SECRET_KEY=config.SECRET_FILE.read_text().strip(),
            SESSION_COOKIE_SECURE=True,
            SESSION_COOKIE_SAMESITE="Lax",
            PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
        )
        app.register_blueprint(auth.bp)
        app.before_request(auth.require_login)
    app.teardown_appcontext(db.close_db)
    db.init_db()
    app.jinja_env.globals.update(config=config)
    for module in (games, registration, teams, records, export, backup, tiesheet):
        app.register_blueprint(module.bp)

    @app.route("/")
    def home():
        return redirect(url_for("registration.register"))

    return app
