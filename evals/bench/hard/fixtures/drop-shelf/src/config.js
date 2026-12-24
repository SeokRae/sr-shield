import { resolve } from "node:path";

const root = resolve(process.env.DATA_DIR ?? "data");

export const config = {
  port: Number(process.env.PORT ?? 8081),
  dbFile: process.env.DB_FILE ?? "shelf.db",
  blobDir: resolve(root, "blobs"),
  exportDir: resolve(root, "exports"),
  importHosts: new Set(["files.example.org", "assets.example.org"]),
};
