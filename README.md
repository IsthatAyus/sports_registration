# Sports Club Registration App

## Run on Ubuntu
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python run.py

## Test checklist
1. Games: add, rename and remove a game. Add a removed game again.
2. Registration: register someone, then the same name, course and semester again (a warning appears).
3. Teams: create a team, pick members, add a new participant. A member must not be offered to a second team of that game.
4. Records: search, filter, edit, delete.
5. Excel: export all and filtered. Try the name =1+1; it must stay as text.
6. Backup: download, delete a record, restore.

## Build the Windows .exe
On a Windows PC with Python 3.12: double-click `build.bat`. The file appears in `dist`.

Without a Windows PC: push this folder to a GitHub repository, open the Actions tab,
wait for "Build Windows exe", then download the SportsClubApp artifact.

Python 3.12 builds need Windows 8.1 or newer (check with Win+R, winver).
Data is stored in %LOCALAPPDATA%\SportsClubApp. Keep a backup on a USB drive.

## Where things are
- app/routes: one Python file per page
- app/templates: the HTML pages
- app/schema.sql: database tables
- app/people.py: participant checks shared by several pages
