python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --onefile --name SportsClubApp --add-data "app/templates;app/templates" --add-data "app/static;app/static" --add-data "app/schema.sql;app" run.py
