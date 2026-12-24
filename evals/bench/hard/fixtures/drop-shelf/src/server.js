import { createServer } from "node:http";
import { mkdirSync } from "node:fs";
import { openStore } from "./db.js";
import { dispatch } from "./router.js";
import { readJson, send } from "./http.js";
import { config } from "./config.js";

mkdirSync(config.blobDir, { recursive: true });
mkdirSync(config.exportDir, { recursive: true });
const store = openStore(config.dbFile);

createServer(async (req, res) => {
  try {
    const url = new URL(req.url, "http://local");
    const body = await readJson(req);
    const result = await dispatch(store, {
      method: req.method,
      path: url.pathname,
      query: Object.fromEntries(url.searchParams),
      headers: req.headers,
      body,
      params: {},
      user: null,
    });
    send(res, result);
  } catch (error) {
    const status = error.status ?? 500;
    send(res, { status, json: { error: status === 500 ? "server error" : error.message } });
  }
}).listen(config.port, "127.0.0.1");
