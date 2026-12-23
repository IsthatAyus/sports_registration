import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime
from io import BytesIO
from pathlib import Path

from flask import Blueprint, flash, redirect, render_template, request, send_file, url_for

from .. import config, db

bp = Blueprint("backup", __name__, url_prefix="/backup")


def copy_db(source, target):
    with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)


def layout(conn):
    return {tuple(r) for r in conn.execute("SELECT type, name, sql FROM sqlite_master")}


def is_valid(path):
    """Accept only a healthy database with exactly this app's tables."""
    try:
        with closing(sqlite3.connect(path)) as conn, closing(sqlite3.connect(":memory:")) as ref:
            ref.executescript(db.SCHEMA.read_text(encoding="utf-8"))
            ref.execute("PRAGMA user_version = 1")
            db.migrate(ref)
            return (layout(conn) == layout(ref)
                    and conn.execute("PRAGMA user_version").fetchone()[0] == 2
                    and conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
                    and not conn.execute("PRAGMA foreign_key_check").fetchall())
    except sqlite3.Error:
        return False


@bp.route("/")
def index():
    return render_template("backup.html")


@bp.post("/download")
def download():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "backup.db"
        copy_db(config.DATABASE, path)
        data = BytesIO(path.read_bytes())
    name = f"sports_backup_{datetime.now():%Y%m%d_%H%M}.db"
    return send_file(data, as_attachment=True, download_name=name)


@bp.post("/restore")
def restore():
    file = request.files.get("file")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "upload.db"
        if file and file.filename:
            file.save(path)
            try:  # bring an older backup up to date before checking it
                with closing(sqlite3.connect(path)) as conn:
                    db.migrate(conn)
            except sqlite3.Error:
                pass
        if not path.exists() or not is_valid(path):
            flash("That file is not a valid backup. Nothing was changed.")
        else:
            copy_db(config.DATABASE, config.DATABASE.with_name("before_restore.db"))
            copy_db(path, config.DATABASE)
            flash("Backup restored.")
    return redirect(url_for(".index"))
