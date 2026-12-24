import { checkPassword, hashPassword, startSession } from "../auth.js";
import { HttpError } from "../http.js";

export function signup(store, { body }) {
  const name = String(body.name ?? "").trim();
  const password = String(body.password ?? "");
  if (!/^[a-z0-9_]{3,32}$/.test(name) || password.length < 10 || store.userByName(name)) {
    throw new HttpError(400, "cannot sign up");
  }
  return { status: 201, json: { id: store.addUser(name, hashPassword(password)) } };
}

export function login(store, { body }) {
  const user = store.userByName(String(body.name ?? ""));
  if (!user || !checkPassword(String(body.password ?? ""), user.pass)) {
    throw new HttpError(401, "wrong name or password");
  }
  return { json: { token: startSession(store, user.id) } };
}

export function logout(store, { headers }) {
  store.dropSession(headers.authorization.split(" ")[1]);
  return { json: {} };
}
