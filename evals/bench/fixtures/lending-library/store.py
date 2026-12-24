import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    email TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'member',
    salt BLOB NOT NULL,
    password_hash BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    member_id INTEGER NOT NULL REFERENCES members(id),
    expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    year INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY,
    member_id INTEGER NOT NULL REFERENCES members(id),
    book_id INTEGER NOT NULL REFERENCES books(id),
    due_at TEXT NOT NULL,
    returned_at TEXT
);
CREATE TABLE IF NOT EXISTS reservations (
    id INTEGER PRIMARY KEY,
    member_id INTEGER NOT NULL REFERENCES members(id),
    book_id INTEGER NOT NULL REFERENCES books(id),
    created_at TEXT NOT NULL
);
"""

AUTHOR_SORTS = {
    "title": "title",
    "year": "year",
    "newest": "year DESC",
}


class Store:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def write(self, sql, args):
        with self.db:
            return self.db.execute(sql, args)

    def add_member(self, name, email, salt, password_hash):
        return self.write(
            "INSERT INTO members (name, email, salt, password_hash) VALUES (?, ?, ?, ?)",
            (name, email, salt, password_hash),
        ).lastrowid

    def find_member(self, name):
        return self.db.execute(
            "SELECT id, salt, password_hash FROM members WHERE name = ?", (name,)
        ).fetchone()

    def add_session(self, token, member_id):
        self.write(
            "INSERT INTO sessions (token, member_id, expires_at) VALUES (?, ?, datetime('now', '+1 day'))",
            (token, member_id),
        )

    def delete_session(self, token):
        self.write("DELETE FROM sessions WHERE token = ?", (token,))

    def session_member(self, token):
        return self.db.execute(
            "SELECT m.id, m.name, m.role FROM sessions s JOIN members m ON m.id = s.member_id "
            "WHERE s.token = ? AND s.expires_at > datetime('now')",
            (token,),
        ).fetchone()

    def search_books(self, keyword, order):
        sql = (
            "SELECT id, title, author, year FROM books "
            "WHERE title LIKE ? ORDER BY " + order + " LIMIT 50"
        )
        return self.db.execute(sql, (f"%{keyword}%",)).fetchall()

    def books_by_author(self, author, sort):
        order = AUTHOR_SORTS.get(sort, "title")
        sql = (
            "SELECT id, title, author, year FROM books "
            "WHERE author = ? ORDER BY " + order + " LIMIT 50"
        )
        return self.db.execute(sql, (author,)).fetchall()

    def add_loan(self, member_id, book_id):
        return self.write(
            "INSERT INTO loans (member_id, book_id, due_at) VALUES (?, ?, datetime('now', '+14 days'))",
            (member_id, book_id),
        ).lastrowid

    def loans_of(self, member_id):
        return self.db.execute(
            "SELECT l.id, b.title, l.due_at, l.returned_at FROM loans l "
            "JOIN books b ON b.id = l.book_id WHERE l.member_id = ? ORDER BY l.id",
            (member_id,),
        ).fetchall()

    def loan_detail(self, loan_id):
        return self.db.execute(
            "SELECT l.id, m.name AS borrower, b.title, l.due_at, l.returned_at FROM loans l "
            "JOIN books b ON b.id = l.book_id JOIN members m ON m.id = l.member_id WHERE l.id = ?",
            (loan_id,),
        ).fetchone()

    def close_loan(self, member_id, loan_id):
        return self.write(
            "UPDATE loans SET returned_at = datetime('now') "
            "WHERE id = ? AND member_id = ? AND returned_at IS NULL",
            (loan_id, member_id),
        ).rowcount

    def add_reservation(self, member_id, book_id):
        return self.write(
            "INSERT INTO reservations (member_id, book_id, created_at) VALUES (?, ?, datetime('now'))",
            (member_id, book_id),
        ).lastrowid

    def reservation_detail(self, member_id, reservation_id):
        return self.db.execute(
            "SELECT r.id, m.name AS holder, b.title, r.created_at FROM reservations r "
            "JOIN books b ON b.id = r.book_id JOIN members m ON m.id = r.member_id "
            "WHERE r.id = ? AND r.member_id = ?",
            (reservation_id, member_id),
        ).fetchone()

    def overdue_loans(self):
        return self.db.execute(
            "SELECT m.email, b.title, l.due_at FROM loans l "
            "JOIN books b ON b.id = l.book_id JOIN members m ON m.id = l.member_id "
            "WHERE l.returned_at IS NULL AND l.due_at < datetime('now')"
        ).fetchall()
