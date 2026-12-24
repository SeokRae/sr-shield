import { userFrom } from "./auth.js";
import { loadTargets } from "./access.js";
import { HttpError } from "./http.js";
import * as accounts from "./routes/accounts.js";
import * as folders from "./routes/folders.js";
import * as files from "./routes/files.js";
import * as bundles from "./routes/bundles.js";
import * as shares from "./routes/shares.js";
import * as imports from "./routes/imports.js";
import * as exporting from "./routes/exports.js";
import * as pages from "./routes/pages.js";

const open = true;

const ROUTES = [
  ["POST", "/signup", accounts.signup, open],
  ["POST", "/login", accounts.login, open],
  ["POST", "/logout", accounts.logout],
  ["POST", "/folders", folders.create],
  ["GET", "/folders/:folderId", folders.list],
  ["GET", "/folders/:folderId/view", pages.listing],
  ["POST", "/folders/:folderId/readers", folders.addReader],
  ["GET", "/folders/:folderId/bundle", bundles.bundle],
  ["POST", "/folders/:folderId/files", files.upload],
  ["POST", "/folders/:folderId/imports", imports.fromUrl],
  ["POST", "/folders/:folderId/export", exporting.run],
  ["GET", "/folders/:folderId/export", exporting.fetchCopy],
  ["GET", "/folders/:folderId/assets", files.asset],
  ["POST", "/folders/:folderId/restore", bundles.restore],
  ["POST", "/folders/:folderId/catalog", imports.fromCatalog],
  ["GET", "/search", files.search],
  ["POST", "/folders/:folderId/titles", files.prefixTitles],
  ["GET", "/files/:fileId", files.download],
  ["GET", "/files/:fileId/checksum", files.checksum],
  ["GET", "/files/:fileId/thumbnail", files.thumbnail],
  ["PUT", "/files/:fileId/title", files.rename],
  ["POST", "/files/:fileId/move", files.move],
  ["DELETE", "/files/:fileId", files.remove],
  ["POST", "/files/:fileId/shares", shares.create],
  ["PATCH", "/shares/:shareId", shares.update],
  ["DELETE", "/shares/:shareId", shares.remove],
  ["GET", "/public/:token", pages.shared, open],
  ["GET", "/public/:token/content", shares.content, open],
];

const COMPILED = ROUTES.map(([method, template, handler, isOpen]) => {
  const source = template
    .replace(/:(\w+Id)/g, "(?<$1>\\d{1,12})")
    .replace(/:(token)/g, "(?<$1>[\\w-]{1,64})");
  return { method, pattern: new RegExp(`^${source}$`), handler, isOpen };
});

export async function dispatch(store, request) {
  for (const { method, pattern, handler, isOpen } of COMPILED) {
    const match = pattern.exec(request.path);
    if (method !== request.method || !match) continue;
    request.params = Object.fromEntries(
      Object.entries(match.groups ?? {}).map(([key, value]) => [key, key.endsWith("Id") ? Number(value) : value]),
    );
    if (!isOpen) {
      request.user = userFrom(store, request.headers);
      if (!request.user) throw new HttpError(401, "login required");
      loadTargets(store, request);
    }
    return handler(store, request);
  }
  throw new HttpError(404, "not found");
}
