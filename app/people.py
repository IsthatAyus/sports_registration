"""Participant helpers shared by the Registration, Teams and Records pages."""
from . import config


def read_person(form):
    """Return (details, error message)."""
    person = {
        "name": " ".join(form.get("name", "").split()),  # tidy spacing
        "semester": form.get("semester", type=int),
        "course": form.get("course"),
        "sex": form.get("sex"),
    }
    ok = (0 < len(person["name"]) <= 100
          and person["semester"] in config.SEMESTERS
          and person["course"] in config.COURSES
          and person["sex"] in config.SEXES)
    return person, None if ok else "Fill in name, semester, course and sex."


def duplicates(conn, p, exclude_id=0):
    return conn.execute(
        "SELECT * FROM participants WHERE name=? AND course=? AND semester=? AND id!=?",
        (p["name"], p["course"], p["semester"], exclude_id)).fetchall()


def add_person(conn, p, game_ids):
    pid = conn.execute(
        "INSERT INTO participants (name, semester, course, sex) VALUES (?,?,?,?)",
        (p["name"], p["semester"], p["course"], p["sex"])).lastrowid
    conn.executemany("INSERT INTO registrations VALUES (?,?)",
                     [(pid, gid) for gid in game_ids])
    return pid
