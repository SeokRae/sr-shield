import { createServer, IncomingMessage, ServerResponse } from "node:http";
import { login, logout, register, sessionUser } from "./auth.ts";
import { openDatabase, Store } from "./db.ts";
import { HttpError, readJson, send } from "./http.ts";
import { changeRole, listUsers } from "./routes/admin.ts";
import { importIssue, previewLink } from "./routes/links.ts";
import { getProfile, updateProfile } from "./routes/profile.ts";
import { createTask, deleteTask, getTask, listTasks, updateTask } from "./routes/tasks.ts";
import type { Handler } from "./types.ts";

const routes: Array<[string, RegExp, Handler]> = [
  ["POST", /^\/logout$/, logout],
  ["GET", /^\/me$/, getProfile],
  ["PATCH", /^\/me$/, updateProfile],
  ["GET", /^\/tasks$/, listTasks],
  ["POST", /^\/tasks$/, createTask],
  ["GET", /^\/tasks\/(\d{1,15})$/, getTask],
  ["PATCH", /^\/tasks\/(\d{1,15})$/, updateTask],
  ["DELETE", /^\/tasks\/(\d{1,15})$/, deleteTask],
  ["POST", /^\/tasks\/(\d{1,15})\/preview$/, previewLink],
  ["POST", /^\/tasks\/(\d{1,15})\/import$/, importIssue],
  ["GET", /^\/admin\/users$/, listUsers],
  ["POST", /^\/admin\/users\/(\d{1,15})\/role$/, changeRole],
];

async function dispatch(store: Store, req: IncomingMessage, res: ServerResponse) {
  const path = new URL(req.url ?? "/", "http://localhost").pathname;
  if (req.method === "POST" && path === "/register") {
    return register(store, await readJson(req), res);
  }
  if (req.method === "POST" && path === "/login") {
    return login(store, await readJson(req), res);
  }
  for (const [method, pattern, handler] of routes) {
    const match = pattern.exec(path);
    if (match && method === req.method) {
      const user = sessionUser(store, req);
      if (!user) return send(res, 401, { error: "login required" });
      return handler({ store, req, res, user, params: match.slice(1).map(Number) });
    }
  }
  return send(res, 404, { error: "not found" });
}

export function createApp(store: Store) {
  return createServer((req, res) => {
    dispatch(store, req, res).catch((error) => {
      const status = error instanceof HttpError ? error.status : 500;
      send(res, status, { error: "request failed" });
    });
  });
}

createApp(openDatabase("todo.db")).listen(3000, "127.0.0.1");
