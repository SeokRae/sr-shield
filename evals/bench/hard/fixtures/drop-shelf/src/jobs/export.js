import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { config } from "../config.js";
import { pathOf } from "../lib/storage.js";

export function writeExport(folder, files) {
  const target = join(config.exportDir, String(folder.id));
  mkdirSync(target, { recursive: true });
  for (const file of files) {
    const destination = join(target, file.title);
    mkdirSync(dirname(destination), { recursive: true });
    copyFileSync(pathOf(file.blob), destination);
  }
  return files.length;
}
