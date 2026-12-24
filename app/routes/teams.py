import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from ..db import get_db
from ..people import add_person, duplicates, read_person, team_version

bp = Blueprint("teams", __name__, url_prefix="/teams")


@bp.route("/", methods=["GET", "POST"])
def index():
    conn = get_db()
    if request.method == "POST":
        gid = request.form.get("game", type=int)
        name = " ".join(request.form.get("name", "").split())[:50] or None
        if not conn.execute("SELECT 1 FROM games WHERE id=? AND active=1 AND kind='team'", (gid,)).fetchone():
            flash("Choose a game.")
        else:
            try:
                with conn:
                    tid = conn.execute("INSERT INTO teams (name, game_id) VALUES (?,?)",
                                       (name, gid)).lastrowid
                return redirect(url_for(".team", tid=tid))
            except sqlite3.IntegrityError:
                flash("That game already has a team with this name.")
    teams = conn.execute(
        """SELECT t.id, t.name, g.name AS game, COUNT(m.participant_id) AS size
           FROM teams t JOIN games g ON g.id=t.game_id
           LEFT JOIN team_members m ON m.team_id=t.id
           GROUP BY t.id ORDER BY g.name, t.id""").fetchall()
    games = conn.execute("SELECT * FROM games WHERE active=1 AND kind='team' ORDER BY name").fetchall()
    return render_template("teams.html", teams=teams, games=games)


@bp.route("/<int:tid>", methods=["GET", "POST"])
def team(tid):
    conn = get_db()
    team = conn.execute(
        "SELECT t.*, g.name AS game, g.active FROM teams t JOIN games g ON g.id=t.game_id "
        "WHERE t.id=?", (tid,)).fetchone()
    if not team:
        abort(404)
    gid = team["game_id"]
    def load_eligible():
        # Registered for this game and not in another team of it
        return conn.execute(
            """SELECT p.*, m.team_id FROM participants p
               JOIN registrations r ON r.participant_id=p.id AND r.game_id=?
               LEFT JOIN team_members m ON m.participant_id=p.id AND m.game_id=r.game_id
               WHERE m.team_id IS NULL OR m.team_id=? ORDER BY p.name""", (gid, tid)).fetchall()

    eligible = load_eligible()
    new, dups = {}, []
    if request.method == "POST" and request.form.get("action") == "new" and team["active"]:
        new, error = read_person(request.form)
        if not error and not request.form.get("force"):
            dups = duplicates(conn, new)
        if error:
            flash(error)
        elif not dups:
            with conn:
                pid = add_person(conn, new, [gid])
                conn.execute("INSERT INTO team_members VALUES (?,?,?)", (tid, pid, gid))
            flash("Participant added to the team.")
            return redirect(url_for(".team", tid=tid))
    elif request.method == "POST":
        name = " ".join(request.form.get("name", "").split())[:50] or None
        try:
            with conn:
                conn.execute("BEGIN IMMEDIATE")  # one writer at a time
                if request.form.get("version") != team_version(conn, tid):
                    flash("Someone else changed this team. Check and try again.")
                    return redirect(url_for(".team", tid=tid))
                eligible = load_eligible()
                current = {p["id"] for p in eligible if p["team_id"]}
                wanted = set(request.form.getlist("members", type=int)) & {p["id"] for p in eligible}
                conn.execute("UPDATE teams SET name=? WHERE id=?", (name, tid))
                conn.executemany(
                    "DELETE FROM team_members WHERE team_id=? AND participant_id=?",
                    [(tid, p) for p in current - wanted])
                conn.executemany("INSERT INTO team_members VALUES (?,?,?)",
                                 [(tid, p, gid) for p in wanted - current])
            flash("Team saved.")
        except sqlite3.IntegrityError:
            flash("Could not save: the team name is taken, or a player just joined another team.")
        return redirect(url_for(".team", tid=tid))
    return render_template("team.html", version=team_version(conn, tid), team=team, eligible=eligible, new=new, dups=dups)


@bp.post("/<int:tid>/delete")
def delete(tid):
    with get_db() as conn:
        conn.execute("DELETE FROM teams WHERE id=?", (tid,))
    flash("Team deleted. Its players are still registered.")
    return redirect(url_for(".index"))
