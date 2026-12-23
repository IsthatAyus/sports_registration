import re
from io import BytesIO

from flask import Blueprint, request, send_file
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font

from ..db import get_db
from .records import search

bp = Blueprint("export", __name__)


def add_row(ws, values):
    ws.append([None] * len(values))
    for cell, value in zip(ws[ws.max_row], values):
        if isinstance(value, str):
            cell.value = ILLEGAL_CHARACTERS_RE.sub("", value)
            cell.data_type = "s"  # always text, never a formula
            if value.startswith(("=", "+", "-", "@")):
                cell.quotePrefix = True
        else:
            cell.value = value


def new_sheet(wb, title, headers, used):
    base = re.sub(r"[\[\]:*?/\\']", " ", title)[:28] or "Game"
    name, n = base, 2
    while name.lower() in used:
        name, n = f"{base} {n}", n + 1
    used.add(name.lower())
    ws = wb.create_sheet(name)
    add_row(ws, headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    ws.freeze_panes = "A2"
    for letter in "ABCDE":
        ws.column_dimensions[letter].width = 24
    return ws


@bp.route("/export")
def export():
    people, teams = search(request.args)
    filtered = any(request.args.values())
    ids = {p["id"] for p in people}
    conn = get_db()
    wb = Workbook()
    wb.remove(wb.active)
    used = {"participants", "history"}
    used.remove("participants")
    ws = new_sheet(wb, "Participants", ["Name", "Semester", "Course", "Sex", "Games"], used)
    for p in people:
        add_row(ws, [p[k] for k in ("name", "semester", "course", "sex", "games")])

    chosen = request.args.get("game", type=int)
    for game in conn.execute("SELECT * FROM games ORDER BY name").fetchall():
        game_teams = [t for t in teams if t["game_id"] == game["id"]]
        registered = {r[0] for r in conn.execute(
            "SELECT participant_id FROM registrations WHERE game_id=?", (game["id"],))}
        if chosen and game["id"] != chosen:
            continue
        if not game["active"] and not registered and not game_teams:
            continue
        if game["kind"] == "individual":
            ws = new_sheet(wb, game["name"], ["Name", "Semester", "Course", "Sex"], used)
            for p in people:
                if p["id"] in registered:
                    add_row(ws, [p["name"], p["semester"], p["course"], p["sex"]])
            continue
        ws = new_sheet(wb, game["name"], ["Team", "Name", "Semester", "Course", "Sex"], used)
        placed = set()
        for t in game_teams:
            members = [m for m in t["members"] if m["id"] in ids]
            placed |= {m["id"] for m in t["members"]}
            for m in members:
                add_row(ws, [t["label"], m["name"], m["semester"], m["course"], m["sex"]])
            if not members and not filtered:
                add_row(ws, [t["label"], "(no members)"])
        for p in people:
            if p["id"] in registered - placed:
                add_row(ws, ["No team", p["name"], p["semester"], p["course"], p["sex"]])

    out = BytesIO()
    wb.save(out)
    out.seek(0)
    return send_file(out, as_attachment=True, download_name="sports_club.xlsx")
