import sqlite3
import threading

SCHEMA = """
CREATE TABLE IF NOT EXISTS members (
  id INTEGER PRIMARY KEY, number INTEGER UNIQUE NOT NULL, name TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL, pin_hash TEXT NOT NULL, plot_code TEXT NOT NULL,
  note TEXT NOT NULL DEFAULT '', reminders INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS plants (
  id INTEGER PRIMARY KEY, member_id INTEGER NOT NULL, species TEXT NOT NULL,
  planted_on TEXT NOT NULL, water_every INTEGER NOT NULL, advice TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS shifts (
  id INTEGER PRIMARY KEY, day TEXT NOT NULL, slot TEXT NOT NULL, member_id INTEGER);
"""


class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        with self.lock:
            self.db.executescript(SCHEMA)

    def query(self, sql, *args):
        with self.lock:
            return self.db.execute(sql, args).fetchall()

    def change(self, sql, *args):
        with self.lock, self.db:
            return self.db.execute(sql, args).rowcount

    def one(self, sql, *args):
        rows = self.query(sql, *args)
        return rows[0] if rows else None

    def member(self, member_id):
        return self.one("SELECT * FROM members WHERE id = ?", member_id)

    def member_by_name(self, name):
        return self.one("SELECT * FROM members WHERE name = ?", name)

    def member_by_number(self, number):
        return self.one("SELECT * FROM members WHERE number = ?", number)

    def add_member(self, number, name, password_hash, pin_hash, plot_code):
        self.change(
            "INSERT INTO members (number, name, password_hash, pin_hash, plot_code) VALUES (?, ?, ?, ?, ?)",
            number, name, password_hash, pin_hash, plot_code)

    def save_note(self, member_id, note):
        self.change("UPDATE members SET note = ? WHERE id = ?", note, member_id)

    def set_reminders(self, member_id, enabled):
        self.change("UPDATE members SET reminders = ? WHERE id = ?", int(enabled), member_id)

    def plants(self, member_id):
        return self.query("SELECT * FROM plants WHERE member_id = ? ORDER BY id LIMIT 30", member_id)

    def add_plant(self, member_id, species, planted_on, water_every, advice):
        self.change(
            "INSERT INTO plants (member_id, species, planted_on, water_every, advice) "
            "SELECT ?, ?, ?, ?, ? WHERE (SELECT COUNT(*) FROM plants WHERE member_id = ?) < 30",
            member_id, species, planted_on, water_every, advice, member_id)

    def upcoming_shifts(self):
        return self.query("SELECT * FROM shifts WHERE day >= date('now') ORDER BY day, slot LIMIT 60")

    def take_shift(self, shift_id, member_id):
        return self.change(
            "UPDATE shifts SET member_id = ? WHERE id = ? AND member_id IS NULL", member_id, shift_id) == 1

    def drop_shift(self, shift_id, member_id):
        return self.change(
            "UPDATE shifts SET member_id = NULL WHERE id = ? AND member_id = ?", shift_id, member_id) == 1
