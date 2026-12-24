"""Admin login, used only by the online version."""
import time

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from . import config

bp = Blueprint("auth", __name__)
failures = {"count": 0, "locked_until": 0.0}


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if time.time() < failures["locked_until"]:
            flash("Too many wrong tries. Wait 5 minutes.")
        elif check_password_hash(config.PASSWORD_FILE.read_text().strip(),
                                 request.form.get("password", "")):
            failures["count"] = 0
            session.clear()
            session["admin"] = True
            session.permanent = True
            return redirect(url_for("home"))
        else:
            failures["count"] += 1
            if failures["count"] >= 5:
                failures.update(count=0, locked_until=time.time() + 300)
            flash("Wrong password.")
    return render_template("login.html")


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


def require_login():
    if request.endpoint not in ("auth.login", "static") and not session.get("admin"):
        return redirect(url_for("auth.login"))
