from getpass import getpass

from werkzeug.security import generate_password_hash

from app import config

password = getpass("New admin password (12+ characters): ")
if len(password) < 12 or password != getpass("Type it again: "):
    raise SystemExit("Too short, or the two did not match. Nothing changed.")
config.PASSWORD_FILE.write_text(generate_password_hash(password))
print("Password saved.")
