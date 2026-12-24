import type { IncomingMessage, ServerResponse } from "node:http";

const MAX_BODY = 64 * 1024;

export class HttpError extends Error {
  status: number;

  constructor(status: number) {
    super(`http ${status}`);
    this.status = status;
  }
}

export async function readJson(req: IncomingMessage): Promise<Record<string, unknown>> {
  const chunks: Buffer[] = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > MAX_BODY) throw new HttpError(413);
    chunks.push(chunk);
  }
  let data: unknown;
  try {
    data = JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}");
  } catch {
    throw new HttpError(400);
  }
  if (typeof data !== "object" || data === null || Array.isArray(data)) throw new HttpError(400);
  return data as Record<string, unknown>;
}

export function text(data: Record<string, unknown>, name: string, limit: number): string {
  const value = data[name];
  if (typeof value !== "string" || value.length === 0 || value.length > limit) {
    throw new HttpError(400);
  }
  return value;
}

export function send(res: ServerResponse, status: number, payload: unknown): void {
  res.writeHead(status, {
    "Content-Type": "application/json",
    "X-Content-Type-Options": "nosniff",
  });
  res.end(JSON.stringify(payload));
}
