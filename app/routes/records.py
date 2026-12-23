from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..db import get_db

bp = Blueprint("records", __name__, url_prefix="/records")


def search(args):
    """Return (participants, teams) matching the filters. Also used by export."""
    conn = get_db()
    q = " ".join(args.get("q", "").split()).lower()
    game = args.get("game", type=int)
    wanted = {k: args.get(k) for k in ("semester", "course", "sex") if args.get(k)}

    def fits(p):
        return all(str(p[k]) == v for k, v in wanted.items())

    teams = [dict(t) for t in conn.execute(
        "SELECT t.*, g.name AS game FROM teams t JOIN games g ON g.id=t.game_id "
        "ORDER BY g.name, t.id")]
    for t in teams:
        t["label"] = t["name"] or f"Team {t['id']}"
        t["members"] = [p for p in conn.execute(
            "SELECT p.* FROM participants p JOIN team_members m ON m.participant_id=p.id "
            "WHERE m.team_id=? ORDER BY p.name", (t["id"],)) if fits(p)]

    people = []
    for row in conn.execute("SELECT * FROM participants ORDER BY name, semester"):
        p = dict(row)
        regs = conn.execute(
            "SELECT g.id, g.name FROM registrations r JOIN games g ON g.id=r.game_id "
            "WHERE r.participant_id=? ORDER BY g.name", (p["id"],)).fetchall()
        p["games"] = ", ".join(r["name"] for r in regs)
        names = [p["name"]] + [t["label"] for t in teams
                               if any(m["id"] == p["id"] for m in t["members"])]
        if (fits(p) and (not game or game in [r["id"] for r in regs])
                and (not q or any(q in n.lower() for n in names))):
            people.append(p)

    teams = [t for t in teams
             if (not game or t["game_id"] == game)
             and (not wanted or t["members"])
             and (not q or any(q in n.lower() for n in
                               [t["label"]] + [m["name"] for m in t["members"]]))]
    return people, teams


@bp.route("/")
def index():
    people, teams = search(request.args)
    games = get_db().execute("SELECT * FROM games ORDER BY name").fetchall()
    return render_template("records.html", people=people, teams=teams, games=games)


@bp.post("/delete/<int:pid>")
def delete(pid):
    with get_db() as conn:
        conn.execute("DELETE FROM participants WHERE id=?", (pid,))
    flash("Participant deleted.")
    return redirect(url_for(".index"))
