import { secureId } from "../lib/ids.js";
import * as storage from "../lib/storage.js";
import { HttpError } from "../http.js";

const WEEK = 7 * 24 * 60 * 60 * 1000;

function ownShare(store, user, shareId) {
  const share = store.share(shareId);
  if (!share || share.owner_id !== user.id) throw new HttpError(404, "not found");
  return share;
}

export function create(store, { user, file, body }) {
  const token = secureId();
  const note = String(body.note ?? "").slice(0, 300);
  const id = store.addShare(file.id, user.id, token, note, Date.now() + WEEK);
  return { status: 201, json: { id, token } };
}

export function update(store, { user, params, body }) {
  const share = ownShare(store, user, params.shareId);
  const id = Number(body.id ?? share.id);
  const note = body.note === undefined ? undefined : String(body.note).slice(0, 300);
  const expires = body.expires === undefined ? undefined : Math.min(Number(body.expires), Date.now() + WEEK);
  store.saveShare({ id, note, expires });
  return { json: {} };
}

export function remove(store, { user, params }) {
  store.dropShare(ownShare(store, user, params.shareId).id);
  return { json: {} };
}

export function content(store, { params }) {
  const share = store.shareByToken(params.token);
  const file = share && store.file(share.file_id);
  if (!file) throw new HttpError(404, "not found");
  return { data: storage.load(file.blob), filename: file.title };
}
