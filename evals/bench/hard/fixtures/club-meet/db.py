import sqlite3
import threading
from dataclasses import dataclass

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY, email TEXT UNIQUE, name TEXT, phone TEXT DEFAULT '',
  bio TEXT DEFAULT '', password_hash TEXT, role TEXT DEFAULT 'user',
  feed_key TEXT, sort_pref TEXT DEFAULT 'name');
CREATE TABLE IF NOT EXISTS groups (
  id INTEGER PRIMARY KEY, name TEXT, join_code TEXT,
  invite_subject TEXT DEFAULT '{group}: {title}',
  reminder_text TEXT DEFAULT 'See you at {meeting.title}, {member.name}.');
CREATE TABLE IF NOT EXISTS memberships (
  group_id INTEGER, user_id INTEGER, role TEXT, PRIMARY KEY (group_id, user_id));
CREATE TABLE IF NOT EXISTS meetings (
  id INTEGER PRIMARY KEY, group_id INTEGER, title TEXT, starts_at TEXT,
  place TEXT, capacity INTEGER DEFAULT 20);
CREATE TABLE IF NOT EXISTS attendance (
  meeting_id INTEGER, user_id INTEGER, answer TEXT, PRIMARY KEY (meeting_id, user_id));
CREATE TABLE IF NOT EXISTS outbox (
  id INTEGER PRIMARY KEY, group_id INTEGER, user_id INTEGER, subject TEXT, body TEXT);
"""

USER_COLUMNS = {"email", "name", "phone", "bio", "password_hash", "role", "feed_key", "sort_pref"}
MEMBER_SORTS = {"name": "u.name", "role": "m.role, u.name", "joined": "m.rowid"}


@dataclass
class User:
    id: int
    email: str
    name: str
    phone: str
    bio: str
    password_hash: str
    role: str
    feed_key: str
    sort_pref: str


def order_by(choice, allowed):
    return allowed.get(choice) or next(iter(allowed.values()))


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.lock = threading.Lock()

    def all(self, sql, args=()):
        with self.lock:
            return [dict(row) for row in self.db.execute(sql, args).fetchall()]

    def one(self, sql, args=()):
        rows = self.all(sql, args)
        return rows[0] if rows else None

    def run(self, sql, args=()):
        with self.lock:
            return self.db.execute(sql, args).lastrowid

    def user(self, user_id):
        row = self.one("SELECT * FROM users WHERE id = ?", (user_id,))
        return User(**row) if row else None

    def user_by_email(self, email):
        row = self.one("SELECT * FROM users WHERE email = ?", (email,))
        return User(**row) if row else None

    def user_by_feed_key(self, key):
        row = self.one("SELECT * FROM users WHERE feed_key = ?", (key,))
        return User(**row) if row else None

    def add_user(self, email, name, password_hash, feed_key):
        return self.run(
            "INSERT INTO users (email, name, password_hash, feed_key) VALUES (?, ?, ?, ?)",
            (email, name, password_hash, feed_key),
        )

    def save_user(self, user_id, fields):
        columns = {key.strip().lower(): value for key, value in fields.items()}
        columns = {key: value for key, value in columns.items() if key in USER_COLUMNS}
        if not columns:
            return
        assignments = ", ".join(f"{key} = ?" for key in columns)
        self.run(f"UPDATE users SET {assignments} WHERE id = ?", (*columns.values(), user_id))

    def is_member(self, user_id):
        return self.one("SELECT 1 FROM memberships WHERE user_id = ?", (user_id,)) is not None

    def membership(self, group_id, user_id):
        row = self.one(
            "SELECT role FROM memberships WHERE group_id = ? AND user_id = ?", (group_id, user_id)
        )
        return row["role"] if row else None

    def set_membership(self, group_id, user_id, role):
        self.run(
            "INSERT INTO memberships (group_id, user_id, role) VALUES (?, ?, ?) "
            "ON CONFLICT (group_id, user_id) DO UPDATE SET role = excluded.role",
            (group_id, user_id, role),
        )

    def members(self, group_id, sort):
        order = order_by(sort, MEMBER_SORTS)
        return self.all(
            "SELECT u.id, u.name, m.role FROM memberships m JOIN users u ON u.id = m.user_id "
            f"WHERE m.group_id = ? ORDER BY {order}",
            (group_id,),
        )

    def group(self, group_id):
        return self.one("SELECT * FROM groups WHERE id = ?", (group_id,))

    def meeting(self, group_id, meeting_id):
        return self.one(
            "SELECT * FROM meetings WHERE id = ? AND group_id = ?", (meeting_id, group_id)
        )

    def meetings(self, group_id, text=None, since=None):
        clauses, args = ["group_id = ?"], [group_id]
        if text:
            clauses.append("title LIKE ?")
            args.append(f"%{text}%")
        if since:
            clauses.append("starts_at >= ?")
            args.append(since)
        return self.all(
            f"SELECT * FROM meetings WHERE {' AND '.join(clauses)} ORDER BY starts_at", args
        )

    def update_meeting(self, meeting_id, fields):
        assignments = ", ".join(f"{key} = ?" for key in fields)
        self.run(f"UPDATE meetings SET {assignments} WHERE id = ?", (*fields.values(), meeting_id))

    def attendance(self, meeting_id):
        return self.all(
            "SELECT u.*, a.answer FROM attendance a JOIN users u ON u.id = a.user_id "
            "WHERE a.meeting_id = ?",
            (meeting_id,),
        )

    def set_answer(self, meeting_id, user_id, answer):
        self.run(
            "INSERT INTO attendance VALUES (?, ?, ?) "
            "ON CONFLICT (meeting_id, user_id) DO UPDATE SET answer = excluded.answer",
            (meeting_id, user_id, answer),
        )

    def attendance_counts(self, group_id, order):
        return self.all(
            "SELECT u.name, COUNT(a.meeting_id) AS attended FROM memberships m "
            "JOIN users u ON u.id = m.user_id "
            "LEFT JOIN attendance a ON a.user_id = u.id AND a.answer = 'yes' "
            "AND a.meeting_id IN (SELECT id FROM meetings WHERE group_id = m.group_id) "
            f"WHERE m.group_id = ? GROUP BY u.id ORDER BY {order}",
            (group_id,),
        )

    def queue_mail(self, group_id, user_id, subject, body):
        self.run(
            "INSERT INTO outbox (group_id, user_id, subject, body) VALUES (?, ?, ?, ?)",
            (group_id, user_id, subject, body),
        )
