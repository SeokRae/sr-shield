import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, user_id INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY,
    owner_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    closed INTEGER NOT NULL DEFAULT 0
);
"""


class Store:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def session_user(self, token):
        row = self.db.execute("SELECT user_id FROM sessions WHERE token = ?", (token,)).fetchone()
        return row["user_id"] if row else None

    def search(self, owner_id, word):
        query = f"SELECT id, title FROM tickets WHERE owner_id = {int(owner_id)} AND title LIKE '%{word}%'"
        return [dict(row) for row in self.db.execute(query)]

    def get(self, ticket_id):
        row = self.db.execute("SELECT id, title, body, closed FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        return dict(row) if row else None

    def close(self, owner_id, ticket_id):
        with self.db:
            cursor = self.db.execute(
                "UPDATE tickets SET closed = 1 WHERE id = ? AND owner_id = ?", (ticket_id, owner_id)
            )
        return cursor.rowcount == 1
