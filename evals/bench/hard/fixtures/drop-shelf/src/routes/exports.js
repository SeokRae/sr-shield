import { readFileSync } from "node:fs";
import { basename, join } from "node:path";
import { config } from "../config.js";
import { writeExport } from "../jobs/export.js";
import * as storage from "../lib/storage.js";
import { HttpError } from "../http.js";

export function run(store, { folder }) {
  const files = store.filesIn(folder.id);
  if (!files.length) throw new HttpError(400, "empty folder");
  return { json: { written: writeExport(folder, files) } };
}

export function fetchCopy(store, { folder, query }) {
  const base = join(config.exportDir, String(folder.id));
  const target = storage.within(base, String(query.name ?? ""));
  let data;
  try {
    data = readFileSync(target);
  } catch {
    throw new HttpError(404, "not found");
  }
  return { data, filename: basename(target) };
}
