import { scryptSync, randomBytes, timingSafeEqual } from "node:crypto";

const DAY = 24 * 60 * 60 * 1000;

export function hashPassword(password, salt = randomBytes(16).toString("hex")) {
  return `${salt}:${scryptSync(password, salt, 32).toString("hex")}`;
}

export function checkPassword(password, stored) {
  const [salt] = stored.split(":");
  return timingSafeEqual(Buffer.from(hashPassword(password, salt)), Buffer.from(stored));
}

export function startSession(store, userId) {
  const token = randomBytes(32).toString("base64url");
  store.addSession(token, userId, Date.now() + DAY);
  return token;
}

export function userFrom(store, headers) {
  const [scheme, token] = (headers.authorization ?? "").split(" ");
  if (scheme !== "Bearer" || !token) return null;
  const session = store.session(token);
  return session ? store.user(session.user_id) : null;
}
