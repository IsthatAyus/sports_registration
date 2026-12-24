"""Knockout tie sheets: random draw, record winners, advance automatically."""
import json
import random
import secrets
from io import BytesIO

from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   send_file, url_for)
from openpyxl import Workbook

from ..db import get_db
from .export import add_row

bp = Blueprint("tiesheet", __name__, url_prefix="/tiesheet")


def entrants(conn, game):
    """Team names for team games, player names for individual games."""
    if game["kind"] == "team":
        return [r["name"] or f"Team {r['id']}" for r in conn.execute(
            "SELECT * FROM teams WHERE game_id=?", (game["id"],))]
    return [f"{p['name']} ({p['course']}, sem {p['semester']})" for p in conn.execute(
        "SELECT p.* FROM participants p JOIN registrations r ON r.participant_id=p.id "
        "WHERE r.game_id=?", (game["id"],))]


def draw(names):
    """Shuffle into first-round slots. None marks a bye."""
    names = random.sample(names, len(names))
    size = 2
    while size < len(names):
        size *= 2
    byes = size - len(names)
    pairs = [(name, None) for name in names[:byes]]
    rest = names[byes:]
    pairs += list(zip(rest[::2], rest[1::2]))
    random.shuffle(pairs)
    return [slot for pair in pairs for slot in pair]


def build(data):
    """Turn the saved draw and picked winners into a list of rounds."""
    current, rounds = data["players"], []
    while len(current) > 1:
        matches = []
        for m in range(len(current) // 2):
            a, b = current[2 * m], current[2 * m + 1]
            bye = not rounds and (a is None or b is None)
            pick = data["winners"].get(f"{len(rounds)}-{m}")
            if bye:
                winner = a or b
            elif a is not None and b is not None and pick in (0, 1):
                winner = (a, b)[pick]
            else:
                winner = None
            matches.append({"a": a, "b": b, "winner": winner, "bye": bye})
        rounds.append(matches)
        current = [match["winner"] for match in matches]
    return rounds


def title(index, total):
    return {1: "Final", 2: "Semi-finals", 3: "Quarter-finals"}.get(total - index, f"Round {index + 1}")


def load(conn, gid):
    row = conn.execute("SELECT data FROM draws WHERE game_id=?", (gid,)).fetchone()
    return json.loads(row["data"]) if row else None


def save(conn, gid, data):
    with conn:
        conn.execute("INSERT OR REPLACE INTO draws (game_id, data) VALUES (?,?)",
                     (gid, json.dumps(data)))


@bp.route("/")
def index():
    conn = get_db()
    games = conn.execute("SELECT * FROM games WHERE active=1 ORDER BY kind, name").fetchall()
    gid = request.args.get("game", type=int)
    game = next((g for g in games if g["id"] == gid), None)
    data = load(conn, gid) if game else None
    rounds = build(data) if data else []
    return render_template("tiesheet.html", games=games, game=game, rounds=rounds, title=title,
                           draw_id=data.get("id", "") if data else "",
                           count=len(entrants(conn, game)) if game else 0)


@bp.post("/<int:gid>/draw")
def make(gid):
    conn = get_db()
    game = conn.execute("SELECT * FROM games WHERE id=? AND active=1", (gid,)).fetchone()
    if not game:
        abort(404)
    names = entrants(conn, game)
    if len(names) < 2:
        flash("At least 2 teams or players are needed for a draw.")
    else:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            old = load(conn, gid)
            if request.form.get("draw", "") != (old or {}).get("id", ""):
                flash("Someone else just made a draw. Here it is.")
            else:
                save(conn, gid, {"id": secrets.token_hex(8),
                                 "players": draw(names), "winners": {}})
    return redirect(url_for(".index", game=gid))


@bp.post("/<int:gid>/winner")
def winner(gid):
    conn = get_db()
    r = request.form.get("round", type=int)
    m = request.form.get("match", type=int)
    side = request.form.get("side", type=int)
    with conn:  # read and write as one step, so no result gets lost
        conn.execute("BEGIN IMMEDIATE")
        data = load(conn, gid)
        rounds = build(data) if data else []
        if (r is None or m is None or side not in (0, 1)
                or not 0 <= r < len(rounds) or not 0 <= m < len(rounds[r])):
            flash("This tie sheet has changed. Here is the latest.")
            return redirect(url_for(".index", game=gid))
        match, key = rounds[r][m], f"{r}-{m}"
        seen = (request.form.get("draw"), request.form.get("seen"))
        now = (data.get("id", ""), str(match["winner"] or ""))
        if seen != now:
            flash("Someone else updated this match. Check the latest result.")
        elif not match["bye"] and match["a"] is not None and match["b"] is not None:
            if data["winners"].get(key) != side:
                data["winners"][key] = side
                # A changed result clears the later matches that depended on it
                later_r, later_m = r + 1, m // 2
                while later_r < len(rounds):
                    data["winners"].pop(f"{later_r}-{later_m}", None)
                    later_r, later_m = later_r + 1, later_m // 2
                save(conn, gid, data)
    return redirect(url_for(".index", game=gid))


@bp.route("/<int:gid>/excel")
def excel(gid):
    conn = get_db()
    data = load(conn, gid)
    if not data:
        abort(404)
    rounds = build(data)
    wb = Workbook()
    ws = wb.active
    ws.title = "Tie sheet"
    add_row(ws, ["Round", "Match", "Side A", "Side B", "Winner"])
    for r, matches in enumerate(rounds):
        for m, match in enumerate(matches):
            empty = "Bye" if match["bye"] else "To be decided"
            add_row(ws, [title(r, len(rounds)), m + 1, match["a"] or empty,
                         match["b"] or empty, match["winner"] or ""])
    for letter, width in zip("ABCDE", (18, 8, 32, 32, 32)):
        ws.column_dimensions[letter].width = width
    out = BytesIO()
    wb.save(out)
    out.seek(0)
    return send_file(out, as_attachment=True, download_name="tie_sheet.xlsx")
