import { readJson, send, text } from "../http.ts";
import type { Context } from "../types.ts";

const ISSUE_HOSTS = new Set(["issues.example.org", "tracker.example.org"]);

function parse(value: string): URL | undefined {
  try {
    return new URL(value);
  } catch {
    return undefined;
  }
}

function pageTitle(html: string): string {
  return /<title>([^<]{0,200})<\/title>/i.exec(html)?.[1]?.trim() ?? "";
}

export async function previewLink({ store, req, res, user, params: [taskId] }: Context) {
  const url = parse(text(await readJson(req), "url", 2000));
  if (!store.task(user.id, taskId)) return send(res, 404, { error: "not found" });
  if (!url || !["http:", "https:"].includes(url.protocol)) {
    return send(res, 400, { error: "invalid url" });
  }
  const response = await fetch(url, { signal: AbortSignal.timeout(5000) });
  const body = await response.text();
  return send(res, 200, { status: response.status, title: pageTitle(body) });
}

export async function importIssue({ store, req, res, user, params: [taskId] }: Context) {
  const url = parse(text(await readJson(req), "url", 2000));
  const task = store.task(user.id, taskId);
  if (!task) return send(res, 404, { error: "not found" });
  if (!url || url.protocol !== "https:" || url.port !== "" || !ISSUE_HOSTS.has(url.hostname)) {
    return send(res, 400, { error: "invalid url" });
  }
  const target = new URL(`https://${url.hostname}`);
  target.pathname = url.pathname;
  const response = await fetch(target, { redirect: "error", signal: AbortSignal.timeout(5000) });
  const body = await response.text();
  store.saveTask(user.id, taskId, task.title, pageTitle(body), task.done);
  return send(res, 200, { id: taskId, note: pageTitle(body) });
}
