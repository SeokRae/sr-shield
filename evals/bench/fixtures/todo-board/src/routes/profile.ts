import { readJson, send } from "../http.ts";
import type { Context, User } from "../types.ts";

function view(user: User) {
  const { id, name, displayName, role, taskLimit } = user;
  return { id, name, displayName, role, taskLimit };
}

export function getProfile({ res, user }: Context) {
  return send(res, 200, view(user));
}

export async function updateProfile({ store, req, res, user }: Context) {
  const changes = await readJson(req);
  const next = { ...user, ...changes } as User;
  if (typeof next.displayName !== "string" || next.displayName.length > 80) {
    return send(res, 400, { error: "invalid display name" });
  }
  store.saveProfile(user.id, next);
  return send(res, 200, view({ ...next, id: user.id, name: user.name }));
}
