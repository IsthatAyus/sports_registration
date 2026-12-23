import secrets

from flask import Flask, redirect, url_for
from flask_wtf import CSRFProtect

from . import config, db
from .routes import backup, export, games, records, registration, teams


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = secrets.token_hex(32)
    app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
    CSRFProtect(app)
    app.teardown_appcontext(db.close_db)
    db.init_db()
    app.jinja_env.globals.update(config=config)
    for module in (games, registration, teams, records, export, backup):
        app.register_blueprint(module.bp)

    @app.route("/")
    def home():
        return redirect(url_for("registration.register"))

    return app
