import { DatabaseSync } from "node:sqlite";

const SCHEMA = `
CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT UNIQUE, pass TEXT);
CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, user_id INTEGER, expires INTEGER);
CREATE TABLE IF NOT EXISTS folders (id INTEGER PRIMARY KEY, owner_id INTEGER, title TEXT);
CREATE TABLE IF NOT EXISTS readers (folder_id INTEGER, user_id INTEGER, PRIMARY KEY (folder_id, user_id));
CREATE TABLE IF NOT EXISTS files (id INTEGER PRIMARY KEY, folder_id INTEGER, blob TEXT, title TEXT, size INTEGER);
CREATE TABLE IF NOT EXISTS shares (id INTEGER PRIMARY KEY, file_id INTEGER, owner_id INTEGER, token TEXT, note TEXT, expires INTEGER);
`;

const FILE_ORDERS = { title: "f.title", size: "f.size DESC", newest: "f.id DESC" };

export function openStore(path) {
  const db = new DatabaseSync(path);
  db.exec(SCHEMA);
  const get = (sql, ...args) => db.prepare(sql).get(...args);
  const all = (sql, ...args) => db.prepare(sql).all(...args);
  const run = (sql, ...args) => db.prepare(sql).run(...args);

  return {
    user: (id) => get("SELECT * FROM users WHERE id = ?", id),
    userByName: (name) => get("SELECT * FROM users WHERE name = ?", name),
    addUser: (name, pass) => Number(run("INSERT INTO users (name, pass) VALUES (?, ?)", name, pass).lastInsertRowid),
    session: (token) => get("SELECT * FROM sessions WHERE token = ? AND expires > ?", token, Date.now()),
    addSession: (token, userId, expires) => run("INSERT INTO sessions VALUES (?, ?, ?)", token, userId, expires),
    dropSession: (token) => run("DELETE FROM sessions WHERE token = ?", token),

    folder: (id) => get("SELECT * FROM folders WHERE id = ?", id),
    addFolder: (ownerId, title) => Number(run("INSERT INTO folders (owner_id, title) VALUES (?, ?)", ownerId, title).lastInsertRowid),
    addReader: (folderId, userId) => run("INSERT OR IGNORE INTO readers VALUES (?, ?)", folderId, userId),
    isReader: (folderId, userId) => Boolean(get("SELECT 1 FROM readers WHERE folder_id = ? AND user_id = ?", folderId, userId)),

    file: (id) => get("SELECT * FROM files WHERE id = ?", id),
    filesByIds: (ids) =>
      ids.length ? all(`SELECT * FROM files WHERE id IN (${ids.map(() => "?").join(",")})`, ...ids) : [],
    filesIn: (folderId, order = "title") =>
      all(`SELECT * FROM files f WHERE f.folder_id = ? ORDER BY ${FILE_ORDERS[order] ?? FILE_ORDERS.title}`, folderId),
    searchFiles: (userId, text) =>
      all(
        "SELECT f.id, f.title, f.folder_id FROM files f JOIN folders d ON d.id = f.folder_id " +
          "WHERE (d.owner_id = ? OR d.id IN (SELECT folder_id FROM readers WHERE user_id = ?)) AND f.title LIKE ?",
        userId,
        userId,
        `%${text}%`,
      ),
    addFile: (folderId, blob, title, size) =>
      Number(run("INSERT INTO files (folder_id, blob, title, size) VALUES (?, ?, ?, ?)", folderId, blob, title, size).lastInsertRowid),
    retitle: (id, title) => run("UPDATE files SET title = ? WHERE id = ?", title, id),
    moveFile: (id, folderId) => run("UPDATE files SET folder_id = ? WHERE id = ?", folderId, id),
    removeFile: (id) => run("DELETE FROM files WHERE id = ?", id),

    share: (id) => get("SELECT * FROM shares WHERE id = ?", id),
    shareByToken: (token) => get("SELECT * FROM shares WHERE token = ? AND expires > ?", token, Date.now()),
    addShare: (fileId, ownerId, token, note, expires) =>
      Number(run("INSERT INTO shares (file_id, owner_id, token, note, expires) VALUES (?, ?, ?, ?, ?)", fileId, ownerId, token, note, expires).lastInsertRowid),
    saveShare: ({ id, note, expires }) =>
      run("UPDATE shares SET note = COALESCE(?, note), expires = COALESCE(?, expires) WHERE id = ?", note ?? null, expires ?? null, id),
    dropShare: (id) => run("DELETE FROM shares WHERE id = ?", id),
  };
}
