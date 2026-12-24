import { HttpError } from "./http.js";

const decisions = new Map();

function remember(key, decide) {
  if (!decisions.has(key)) decisions.set(key, decide());
  return decisions.get(key);
}

export function forget(folderId, userId) {
  decisions.delete(`${folderId}${userId}`);
}

export function canReadFolder(store, user, folder) {
  if (!folder) return false;
  return remember(`${folder.id}${user.id}`, () => folder.owner_id === user.id || store.isReader(folder.id, user.id));
}

export function canWriteFolder(store, user, folder) {
  return Boolean(folder) && folder.owner_id === user.id;
}

export function loadTargets(store, request) {
  const allowed = request.method === "GET" ? canReadFolder : canWriteFolder;
  const { folderId, fileId } = request.params;
  if (folderId !== undefined) {
    const folder = store.folder(folderId);
    if (!allowed(store, request.user, folder)) throw new HttpError(404, "not found");
    request.folder = folder;
  }
  if (fileId !== undefined) {
    const file = store.file(fileId);
    if (!file || !allowed(store, request.user, store.folder(file.folder_id))) {
      throw new HttpError(404, "not found");
    }
    request.file = file;
  }
}
