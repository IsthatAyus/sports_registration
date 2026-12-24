import sqlite3
from contextlib import closing
from pathlib import Path

from flask import g

from . import config

SCHEMA = Path(__file__).with_name("schema.sql")


def connect(path=None):
    conn = sqlite3.connect(path or config.DATABASE, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db():
    if "db" not in g:
        g.db = connect()
    return g.db


def close_db(error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def migrate(conn):
    """Upgrade an older database: 2 adds game types, 3 adds tie sheets."""
    if conn.execute("PRAGMA user_version").fetchone()[0] == 1:
        conn.execute("ALTER TABLE games ADD COLUMN kind TEXT NOT NULL DEFAULT 'team' "
                     "CHECK (kind IN ('team', 'individual'))")
        conn.execute("PRAGMA user_version = 2")
        conn.commit()


    if conn.execute("PRAGMA user_version").fetchone()[0] == 2:
        conn.execute("CREATE TABLE draws (game_id INTEGER PRIMARY KEY "
                     "REFERENCES games(id) ON DELETE CASCADE, data TEXT NOT NULL)")
        conn.execute("PRAGMA user_version = 3")
        conn.commit()


def init_db():
    with closing(connect()) as conn:
        if conn.execute("PRAGMA user_version").fetchone()[0] >= 1:
            migrate(conn)  # upgrades an older database, keeping its data
            return
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        conn.executemany("INSERT OR IGNORE INTO games (name) VALUES (?)",
                         [(n,) for n in config.STARTING_GAMES])
        conn.execute("PRAGMA user_version = 1")
        conn.commit()
        migrate(conn)
