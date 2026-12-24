import { randomUUID } from "node:crypto";
import { config } from "../config.js";
import * as storage from "../lib/storage.js";
import { HttpError } from "../http.js";

const CATALOG = "https://files.example.org";

export async function fromCatalog(store, { folder, body }) {
  const path = String(body.path ?? "");
  if (!path.startsWith("/")) throw new HttpError(400, "bad path");
  const response = await fetch(new URL(path, CATALOG), { redirect: "error", signal: AbortSignal.timeout(5000) });
  if (!response.ok) throw new HttpError(502, "download failed");
  const data = Buffer.from(await response.arrayBuffer());
  const key = `${folder.id}/${randomUUID()}`;
  storage.save(key, data);
  return { status: 201, json: { id: store.addFile(folder.id, key, "catalog item", data.length) } };
}

export async function fromUrl(store, { folder, body }) {
  let source;
  try {
    source = new URL(String(body.url ?? ""));
  } catch {
    throw new HttpError(400, "bad url");
  }
  if (source.protocol !== "https:" || !config.importHosts.has(source.hostname) || source.port) {
    throw new HttpError(400, "host not allowed");
  }
  const response = await fetch(source, { redirect: "error", signal: AbortSignal.timeout(5000) });
  if (!response.ok) throw new HttpError(502, "download failed");
  const data = Buffer.from(await response.arrayBuffer());
  const key = `${folder.id}/${randomUUID()}`;
  storage.save(key, data);
  const title = source.pathname.split("/").pop() || "download";
  return { status: 201, json: { id: store.addFile(folder.id, key, title, data.length) } };
}
