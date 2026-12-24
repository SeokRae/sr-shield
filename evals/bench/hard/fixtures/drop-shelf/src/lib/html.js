export function escapeText(value) {
  return String(value).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

export function page(title, content) {
  return `<!doctype html><meta charset="utf-8"><title>${escapeText(title)}</title><main>${content}</main>`;
}
