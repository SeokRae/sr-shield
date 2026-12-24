import { forget } from "../access.js";
import { HttpError } from "../http.js";

export function create(store, { user, body }) {
  const title = String(body.title ?? "").slice(0, 120);
  return { status: 201, json: { id: store.addFolder(user.id, title) } };
}

export function list(store, { folder, query }) {
  const files = store.filesIn(folder.id, query.order).map(({ id, title, size }) => ({ id, title, size }));
  return { json: { title: folder.title, files } };
}

export function addReader(store, { folder, body }) {
  const reader = store.userByName(String(body.name ?? ""));
  if (!reader) throw new HttpError(404, "no such user");
  store.addReader(folder.id, reader.id);
  forget(folder.id, reader.id);
  return { json: {} };
}
