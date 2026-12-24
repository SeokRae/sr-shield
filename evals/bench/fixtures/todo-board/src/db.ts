import { DatabaseSync } from "node:sqlite";
import type { User } from "./types.ts";

const SCHEMA = `
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY,
  name TEXT UNIQUE NOT NULL,
  display_name TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'member',
  task_limit INTEGER NOT NULL DEFAULT 100,
  salt BLOB NOT NULL,
  password_hash BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
  token TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id),
  expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
  id INTEGER PRIMARY KEY,
  owner_id INTEGER NOT NULL REFERENCES users(id),
  title TEXT NOT NULL,
  note TEXT NOT NULL DEFAULT '',
  done INTEGER NOT NULL DEFAULT 0
);
`;

export class Store {
  private db: DatabaseSync;

  constructor(db: DatabaseSync) {
    this.db = db;
  }

  addUser(name: string, salt: Uint8Array, passwordHash: Uint8Array) {
    const result = this.db
      .prepare("INSERT INTO users (name, display_name, salt, password_hash) VALUES (?, ?, ?, ?)")
      .run(name, name, salt, passwordHash);
    return Number(result.lastInsertRowid);
  }

  credentials(name: string) {
    return this.db
      .prepare("SELECT id, salt, password_hash AS passwordHash FROM users WHERE name = ?")
      .get(name) as { id: number; salt: Uint8Array; passwordHash: Uint8Array } | undefined;
  }

  addSession(token: string, userId: number) {
    this.db
      .prepare("INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, datetime('now', '+1 day'))")
      .run(token, userId);
  }

  deleteSession(token: string) {
    this.db.prepare("DELETE FROM sessions WHERE token = ?").run(token);
  }

  sessionUser(token: string) {
    return this.db
      .prepare(
        `SELECT u.id, u.name, u.display_name AS displayName, u.role, u.task_limit AS taskLimit
         FROM sessions s JOIN users u ON u.id = s.user_id
         WHERE s.token = ? AND s.expires_at > datetime('now')`,
      )
      .get(token) as User | undefined;
  }

  saveProfile(userId: number, profile: User) {
    this.db
      .prepare("UPDATE users SET display_name = ?, role = ?, task_limit = ? WHERE id = ?")
      .run(profile.displayName, profile.role, profile.taskLimit, userId);
  }

  allUsers() {
    return this.db
      .prepare("SELECT id, name, display_name AS displayName, role FROM users ORDER BY id")
      .all();
  }

  setRole(userId: number, role: string) {
    return this.db.prepare("UPDATE users SET role = ? WHERE id = ?").run(role, userId).changes;
  }

  tasks(ownerId: number) {
    return this.db
      .prepare("SELECT id, title, done FROM tasks WHERE owner_id = ? ORDER BY id")
      .all(ownerId);
  }

  countTasks(ownerId: number) {
    const row = this.db
      .prepare("SELECT COUNT(*) AS total FROM tasks WHERE owner_id = ?")
      .get(ownerId) as { total: number };
    return row.total;
  }

  task(ownerId: number, taskId: number) {
    return this.db
      .prepare("SELECT id, title, note, done FROM tasks WHERE id = ? AND owner_id = ?")
      .get(taskId, ownerId) as { id: number; title: string; note: string; done: number } | undefined;
  }

  addTask(ownerId: number, title: string) {
    const result = this.db.prepare("INSERT INTO tasks (owner_id, title) VALUES (?, ?)").run(ownerId, title);
    return Number(result.lastInsertRowid);
  }

  saveTask(ownerId: number, taskId: number, title: string, note: string, done: number) {
    this.db
      .prepare("UPDATE tasks SET title = ?, note = ?, done = ? WHERE id = ? AND owner_id = ?")
      .run(title, note, done, taskId, ownerId);
  }

  removeTask(ownerId: number, taskId: number) {
    return this.db.prepare("DELETE FROM tasks WHERE id = ? AND owner_id = ?").run(taskId, ownerId).changes;
  }
}

export function openDatabase(path: string): Store {
  const db = new DatabaseSync(path);
  db.exec(SCHEMA);
  return new Store(db);
}
