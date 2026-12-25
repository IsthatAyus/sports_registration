import os
from pathlib import Path


def get_data_dir():
    """Folder that stores the database (outside the .exe)."""
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path.home() / ".local" / "share"
    data_dir = base / "SportsClubApp"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


DATA_DIR = get_data_dir()
DATABASE = DATA_DIR / "sports_club.db"
PASSWORD_FILE = DATA_DIR / "admin_password.txt"
SECRET_FILE = DATA_DIR / "secret_key.txt"
HOST = "127.0.0.1"
PORT = 5000
COURSES = ("BCSIT", "BBA", "BBA Finance", "MBA")
SEXES = ("Male", "Female")
SEMESTERS = range(1, 9)
STARTING_GAMES = ("Futsal", "Cricket", "Volleyball")
