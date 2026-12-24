import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import db
import router


class Request:
    def __init__(self, method, target, headers, body):
        parts = urlsplit(target)
        self.method = method
        self.path = parts.path
        self.query = {k: v[-1] for k, v in parse_qs(parts.query).items()}
        self.headers = headers
        self.body = body
        self.params = {}
        self.user = None


def make_handler(store):
    class Handler(BaseHTTPRequestHandler):
        def serve(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length > 64_000:
                return self.reply(413, {"error": "too large"})
            try:
                body = json.loads(self.rfile.read(length) or "{}")
            except ValueError:
                return self.reply(400, {"error": "bad json"})
            if not isinstance(body, dict):
                return self.reply(400, {"error": "bad json"})
            request = Request(self.command, self.path, self.headers, body)
            try:
                status, payload = router.dispatch(store, request)
            except (KeyError, TypeError, ValueError):
                status, payload = 400, {"error": "bad request"}
            self.reply(status, payload)

        def reply(self, status, payload):
            text = payload if isinstance(payload, str) else json.dumps(payload)
            kind = "text/calendar" if isinstance(payload, str) else "application/json"
            data = text.encode()
            self.send_response(status)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = do_PUT = do_DELETE = serve

        def log_message(self, *args):
            pass

    return Handler


if __name__ == "__main__":
    store = db.Store(os.environ.get("APP_DB", "club.db"))
    port = int(os.environ.get("PORT", "8080"))
    ThreadingHTTPServer(("127.0.0.1", port), make_handler(store)).serve_forever()
