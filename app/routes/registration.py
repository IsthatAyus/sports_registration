import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..db import get_db
from ..people import add_person, duplicates, read_person

bp = Blueprint("registration", __name__)


def save_team(conn, pid, gid, choice, new_name, active):
    """choice is '' (no team), 'new', or a team id."""
    conn.execute("DELETE FROM team_members WHERE participant_id=? AND game_id=?", (pid, gid))
    if not choice:
        return
    if choice == "new" and active:
        tid = conn.execute("INSERT INTO teams (name, game_id) VALUES (?,?)",
                           (" ".join(new_name.split())[:50] or None, gid)).lastrowid
    else:
        row = conn.execute("SELECT id FROM teams WHERE id=? AND game_id=?",
                           (choice, gid)).fetchone()
        if not row:
            return
        tid = row["id"]
    conn.execute("INSERT INTO team_members VALUES (?,?,?)", (tid, pid, gid))


@bp.route("/register", methods=["GET", "POST"], defaults={"pid": 0})
@bp.route("/participants/<int:pid>", methods=["GET", "POST"])
def register(pid):
    """Add a participant (pid 0) or edit one."""
    conn = get_db()
    person = conn.execute("SELECT * FROM participants WHERE id=?", (pid,)).fetchone()
    if pid and not person:
        abort(404)
    current = {r[0] for r in conn.execute(
        "SELECT game_id FROM registrations WHERE participant_id=?", (pid,))}
    games = [g for g in conn.execute("SELECT * FROM games ORDER BY name")
             if g["active"] or g["id"] in current]
    selected, dups = current, []
    chosen = {r["game_id"]: str(r["team_id"]) for r in conn.execute(
        "SELECT game_id, team_id FROM team_members WHERE participant_id=?", (pid,))}
    new_names = {}

    if request.method == "POST":
        person, error = read_person(request.form)
        selected = set(request.form.getlist("games", type=int)) & {g["id"] for g in games}
        chosen = {g["id"]: request.form.get(f"team_{g['id']}", "") for g in games}
        new_names = {g["id"]: request.form.get(f"newteam_{g['id']}", "") for g in games}
        if not error and not selected:
            error = "Choose at least one game."
        if not error and not request.form.get("force"):
            dups = duplicates(conn, person, pid)
        if error:
            flash(error)
        elif not dups:
            try:
                with conn:  # everything is saved together, or nothing is
                    if pid:
                        conn.execute(
                            "UPDATE participants SET name=?, semester=?, course=?, sex=? WHERE id=?",
                            (person["name"], person["semester"], person["course"],
                             person["sex"], pid))
                        conn.executemany(
                            "DELETE FROM registrations WHERE participant_id=? AND game_id=?",
                            [(pid, g) for g in current - selected])
                        conn.executemany("INSERT INTO registrations VALUES (?,?)",
                                         [(pid, g) for g in selected - current])
                        saved_id = pid
                    else:
                        saved_id = add_person(conn, person, selected)
                    for g in games:
                        if g["id"] in selected and g["kind"] == "team":
                            save_team(conn, saved_id, g["id"], chosen[g["id"]],
                                      new_names[g["id"]], g["active"])
                flash("Saved.")
                return redirect(url_for("records.index" if pid else ".register"))
            except sqlite3.IntegrityError:
                flash("That team name is already used in this game. Pick it from the list instead.")

    teams = conn.execute("SELECT * FROM teams ORDER BY id").fetchall()
    return render_template("registration.html", pid=pid, person=person or {}, games=games,
                           selected=selected, dups=dups, teams=teams, chosen=chosen,
                           new_names=new_names)
