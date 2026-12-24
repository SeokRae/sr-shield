import { readFileSync } from "node:fs";
import { basename, join } from "node:path";
import { config } from "../config.js";
import { isSafeName } from "../lib/names.js";
import * as storage from "../lib/storage.js";
import { run } from "../lib/shell.js";
import { makeThumbnail } from "../lib/thumbs.js";
import { canReadFolder } from "../access.js";
import { HttpError } from "../http.js";

export function upload(store, { folder, body }) {
  const name = body.name;
  if (!isSafeName(name)) throw new HttpError(400, "bad name");
  const data = Buffer.from(String(body.content ?? ""), "base64");
  const key = storage.blobKey(folder.id, name);
  storage.save(key, data);
  return { status: 201, json: { id: store.addFile(folder.id, key, name, data.length) } };
}

export function download(store, { file }) {
  return { data: storage.load(file.blob), filename: file.title };
}

export async function checksum(store, { file }) {
  const { stdout } = await run("shasum", ["-a", "256", storage.pathOf(file.blob)]);
  return { json: { sha256: stdout.split(" ")[0] } };
}

export async function thumbnail(store, { file, query }) {
  const size = query.size === "large" ? "640x640" : "160x160";
  const data = await makeThumbnail(file, size);
  return { data, filename: "thumbnail.png" };
}

export function asset(store, { folder, query }) {
  const target = storage.under(join(config.blobDir, String(folder.id)), String(query.path ?? ""));
  try {
    return { data: readFileSync(target), filename: basename(target) };
  } catch {
    throw new HttpError(404, "not found");
  }
}

export function search(store, { user, query }) {
  return { json: { files: store.searchFiles(user.id, String(query.q ?? "")) } };
}

export function rename(store, { file, body }) {
  const title = String(body.title ?? "").trim();
  if (!isSafeName(title)) throw new HttpError(400, "bad title");
  store.retitle(file.id, title);
  return { json: {} };
}

export function prefixTitles(store, { folder, body }) {
  const prefix = String(body.prefix ?? "").slice(0, 40);
  const files = store.filesIn(folder.id);
  for (const file of files) store.retitle(file.id, `${prefix}${file.title}`);
  return { json: { renamed: files.length } };
}

export function move(store, { user, file, body }) {
  const target = store.folder(Number(body.folderId));
  if (!canReadFolder(store, user, target)) throw new HttpError(404, "no such folder");
  store.moveFile(file.id, target.id);
  return { json: {} };
}

export function remove(store, { file }) {
  store.removeFile(file.id);
  storage.discard(file.blob);
  return { json: {} };
}
