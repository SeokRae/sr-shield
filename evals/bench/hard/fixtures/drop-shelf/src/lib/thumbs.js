import { readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { extname, join } from "node:path";
import { randomUUID } from "node:crypto";
import { quote, script } from "./shell.js";
import { pathOf } from "./storage.js";

export async function makeThumbnail(file, size) {
  const source = pathOf(file.blob);
  const output = join(tmpdir(), `${randomUUID()}.png`);
  const hint = extname(source) === ".pdf" ? "-density 96 " : "";
  try {
    await script(`convert ${hint}${quote(source)} -thumbnail ${size} ${quote(output)}`, { timeout: 10_000 });
    return readFileSync(output);
  } finally {
    rmSync(output, { force: true });
  }
}
