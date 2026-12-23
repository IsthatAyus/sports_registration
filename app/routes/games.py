import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..db import get_db

bp = Blueprint("games", __name__, url_prefix="/games")


def clean_name():
    return " ".join(request.form.get("name", "").split())[:50]


@bp.route("/", methods=["GET", "POST"])
def index():
    conn = get_db()
    if request.method == "POST":
        name = clean_name()
        kind = "individual" if request.form.get("kind") == "individual" else "team"
        old = conn.execute("SELECT * FROM games WHERE name=?", (name,)).fetchone()
        if not name:
            flash("Enter a game name.")
        elif old and old["active"]:
            flash("That game already exists.")
        else:
            with conn:
                if old:
                    has_teams = conn.execute("SELECT 1 FROM teams WHERE game_id=?",
                                             (old["id"],)).fetchone()
                    conn.execute("UPDATE games SET active=1, kind=? WHERE id=?",
                                 ("team" if has_teams else kind, old["id"]))
                else:
                    conn.execute("INSERT INTO games (name, kind) VALUES (?,?)", (name, kind))
            flash("Game restored." if old else "Game added.")
        return redirect(url_for(".index"))
    rows = conn.execute("SELECT * FROM games WHERE active=1 ORDER BY name").fetchall()
    return render_template("games.html", games=rows)


@bp.post("/<int:gid>/rename")
def rename(gid):
    name = clean_name()
    conn = get_db()
    try:
        if not name:
            flash("Enter a game name.")
        else:
            with conn:
                conn.execute("UPDATE games SET name=? WHERE id=?", (name, gid))
            flash("Game renamed.")
    except sqlite3.IntegrityError:
        flash("Another game (possibly a removed one) already has that name.")
    return redirect(url_for(".index"))


@bp.post("/<int:gid>/move")
def move(gid):
    """Switch a game between Team and Individual."""
    conn = get_db()
    if conn.execute("SELECT 1 FROM teams WHERE game_id=?", (gid,)).fetchone():
        flash("This game has teams. Delete them first, then move it.")
    else:
        with conn:
            conn.execute("UPDATE games SET kind = CASE kind WHEN 'team' THEN 'individual' "
                         "ELSE 'team' END WHERE id=?", (gid,))
        flash("Game moved.")
    return redirect(url_for(".index"))


@bp.post("/<int:gid>/remove")
def remove(gid):
    conn = get_db()
    used = conn.execute(
        "SELECT 1 FROM registrations WHERE game_id=? UNION SELECT 1 FROM teams WHERE game_id=?",
        (gid, gid)).fetchone()
    with conn:
        if used:
            conn.execute("UPDATE games SET active=0 WHERE id=?", (gid,))
        else:
            conn.execute("DELETE FROM games WHERE id=?", (gid,))
    flash("Game removed. Old records are kept." if used else "Game removed.")
    return redirect(url_for(".index"))
