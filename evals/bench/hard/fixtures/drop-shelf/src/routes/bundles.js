import * as storage from "../lib/storage.js";
import { HttpError } from "../http.js";

const TRAVERSAL = /\.\.|[\/\\]/g;

export function restore(store, { folder, body }) {
  const entries = Array.isArray(body.entries) ? body.entries.slice(0, 50) : [];
  const restored = [];
  for (const entry of entries) {
    const title = String(entry.title ?? "");
    if (!title || title.length > 120 || TRAVERSAL.test(title)) throw new HttpError(400, "bad title");
    const data = Buffer.from(String(entry.content ?? ""), "base64");
    const key = `${folder.id}/${title}`;
    storage.save(key, data);
    restored.push(store.addFile(folder.id, key, title, data.length));
  }
  return { status: 201, json: { restored } };
}

export function bundle(store, { folder, query }) {
  const ids = String(query.ids ?? "")
    .split(",")
    .map(Number)
    .filter(Number.isInteger)
    .slice(0, 50);
  const picked = ids.length ? store.filesByIds(ids) : store.filesIn(folder.id);
  if (!picked.some((file) => file.folder_id === folder.id)) throw new HttpError(404, "nothing to bundle");
  const entries = picked.map((file) => ({ title: file.title, content: storage.load(file.blob).toString("base64") }));
  return { json: { folder: folder.title, entries } };
}
