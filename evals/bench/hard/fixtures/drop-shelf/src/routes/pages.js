import { escapeText, page } from "../lib/html.js";
import { HttpError } from "../http.js";

export function shared(store, { params }) {
  const share = store.shareByToken(params.token);
  const file = share && store.file(share.file_id);
  if (!file) throw new HttpError(404, "not found");
  const link = `/public/${encodeURIComponent(share.token)}/content`;
  return {
    html: page(
      file.title,
      `<h1>${escapeText(file.title)}</h1>` +
        `<a href="${link}" title='${escapeText(share.note)}'>Download</a>`,
    ),
  };
}

export function listing(store, { folder, query }) {
  const rows = store
    .filesIn(folder.id, query.order)
    .map((file) => `<li><a href="/files/${file.id}">${escapeText(file.title)}</a> ${file.size} bytes</li>`);
  return { html: page(folder.title, `<h1>${escapeText(folder.title)}</h1><ul>${rows.join("")}</ul>`) };
}
