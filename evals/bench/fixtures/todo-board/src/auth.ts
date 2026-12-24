import { randomBytes, scryptSync, timingSafeEqual } from "node:crypto";
import type { IncomingMessage, ServerResponse } from "node:http";
import type { Store } from "./db.ts";
import { send, text } from "./http.ts";
import type { Context, User } from "./types.ts";

const hashPassword = (password: string, salt: Uint8Array) => scryptSync(password, salt, 32);

function bearer(req: IncomingMessage): string {
  const header = req.headers.authorization ?? "";
  return header.startsWith("Bearer ") ? header.slice(7) : "";
}

export function sessionUser(store: Store, req: IncomingMessage): User | undefined {
  return store.sessionUser(bearer(req));
}

export function register(store: Store, data: Record<string, unknown>, res: ServerResponse) {
  const name = text(data, "name", 64);
  const password = text(data, "password", 256);
  if (store.credentials(name)) return send(res, 409, { error: "name taken" });
  const salt = randomBytes(16);
  const id = store.addUser(name, salt, hashPassword(password, salt));
  return send(res, 201, { id });
}

export function login(store: Store, data: Record<string, unknown>, res: ServerResponse) {
  const name = text(data, "name", 64);
  const password = text(data, "password", 256);
  const found = store.credentials(name);
  if (!found || !timingSafeEqual(found.passwordHash, hashPassword(password, found.salt))) {
    return send(res, 401, { error: "invalid credentials" });
  }
  const token = randomBytes(32).toString("base64url");
  store.addSession(token, found.id);
  return send(res, 200, { token });
}

export function logout({ store, req, res }: Context) {
  store.deleteSession(bearer(req));
  return send(res, 200, { ok: true });
}
