import { mkdirSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import { dirname, join, resolve, sep } from "node:path";
import { config } from "../config.js";
import { HttpError } from "../http.js";

export function blobKey(folderId, name) {
  return join(String(folderId), decodeURIComponent(name));
}

export function pathOf(key) {
  return join(config.blobDir, key);
}

export function save(key, data) {
  mkdirSync(dirname(pathOf(key)), { recursive: true });
  writeFileSync(pathOf(key), data);
}

export const load = (key) => readFileSync(pathOf(key));

export const discard = (key) => rmSync(pathOf(key), { force: true });

export function under(base, relative) {
  const root = resolve(base);
  const target = resolve(root, relative);
  if (!target.startsWith(root)) throw new HttpError(400, "bad path");
  return target;
}

export function within(base, relative) {
  const target = resolve(base, decodeURIComponent(relative));
  if (!target.startsWith(resolve(base) + sep)) throw new HttpError(400, "bad path");
  return target;
}
