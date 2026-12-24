export class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

export async function readJson(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > 8_000_000) throw new HttpError(413, "too large");
    chunks.push(chunk);
  }
  if (!size) return {};
  try {
    const value = JSON.parse(Buffer.concat(chunks).toString("utf8"));
    if (value && typeof value === "object" && !Array.isArray(value)) return value;
  } catch {
    throw new HttpError(400, "bad json");
  }
  throw new HttpError(400, "bad json");
}

export function send(res, { status = 200, json, html, data, filename }) {
  const headers = { "x-content-type-options": "nosniff" };
  let payload;
  if (html !== undefined) {
    headers["content-type"] = "text/html; charset=utf-8";
    payload = html;
  } else if (data !== undefined) {
    headers["content-type"] = "application/octet-stream";
    headers["content-disposition"] = `attachment; filename="${encodeURIComponent(filename)}"`;
    payload = data;
  } else {
    headers["content-type"] = "application/json";
    payload = JSON.stringify(json ?? {});
  }
  res.writeHead(status, headers);
  res.end(payload);
}
