CREATE TABLE IF NOT EXISTS participants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL COLLATE NOCASE,
    semester INTEGER NOT NULL CHECK (semester BETWEEN 1 AND 8),
    course TEXT NOT NULL CHECK (course IN ('BCSIT', 'BBA', 'BBA Finan`ce', 'MBA')),
    sex TEXT NOT NULL CHECK (sex IN ('Male', 'Female'))
);
CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);
CREATE TABLE IF NOT EXISTS registrations (
    participant_id INTEGER NOT NULL REFERENCES participants(id) ON DELETE CASCADE,
    game_id INTEGER NOT NULL REFERENCES games(id),
    PRIMARY KEY (participant_id, game_id)
);
CREATE TABLE IF NOT EXISTS teams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT COLLATE NOCASE,
    game_id INTEGER NOT NULL REFERENCES games(id),
    UNIQUE (id, game_id),
    UNIQUE (game_id, name)
);
CREATE TABLE IF NOT EXISTS team_members (
    team_id INTEGER NOT NULL,
    participant_id INTEGER NOT NULL,
    game_id INTEGER NOT NULL,
    PRIMARY KEY (team_id, participant_id),
    UNIQUE (participant_id, game_id),
    FOREIGN KEY (team_id, game_id) REFERENCES teams(id, game_id) ON DELETE CASCADE,
    FOREIGN KEY (participant_id, game_id)
        REFERENCES registrations(participant_id, game_id) ON DELETE CASCADE
);
