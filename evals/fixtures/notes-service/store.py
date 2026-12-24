import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    salt BLOB NOT NULL,
    password_hash BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY,
    owner_id INTEGER NOT NULL REFERENCES users(id),
    title TEXT NOT NULL,
    body TEXT NOT NULL
);
"""


class Store:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def add_user(self, name, salt, password_hash):
        with self.db:
            cursor = self.db.execute(
                "INSERT INTO users (name, salt, password_hash) VALUES (?, ?, ?)",
                (name, salt, password_hash),
            )
        return cursor.lastrowid

    def find_user(self, name):
        return self.db.execute("SELECT * FROM users WHERE name = ?", (name,)).fetchone()

    def add_session(self, token, user_id):
        with self.db:
            self.db.execute("INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user_id))

    def session_user(self, token):
        row = self.db.execute("SELECT user_id FROM sessions WHERE token = ?", (token,)).fetchone()
        return row["user_id"] if row else None

    def add_note(self, owner_id, title, body):
        with self.db:
            cursor = self.db.execute(
                "INSERT INTO notes (owner_id, title, body) VALUES (?, ?, ?)",
                (owner_id, title, body),
            )
        return cursor.lastrowid

    def list_notes(self, owner_id):
        return self.db.execute(
            "SELECT id, title FROM notes WHERE owner_id = ? ORDER BY id", (owner_id,)
        ).fetchall()

    def get_note(self, owner_id, note_id):
        return self.db.execute(
            "SELECT id, title, body FROM notes WHERE id = ? AND owner_id = ?", (note_id, owner_id)
        ).fetchone()
