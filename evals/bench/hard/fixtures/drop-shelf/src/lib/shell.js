import { exec, execFile } from "node:child_process";
import { promisify } from "node:util";

export const run = promisify(execFile);
export const script = promisify(exec);

export function quote(value) {
  return `"${String(value).replace(/["\\$]/g, "\\$&")}"`;
}
