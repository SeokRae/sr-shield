import json
import re
from http import HTTPStatus
from wsgiref.simple_server import make_server

import auth
from store import Store


class Request:
    def __init__(self, environ):
        self.method = environ["REQUEST_METHOD"]
        self.path = environ.get("PATH_INFO", "/")
        self.query = environ.get("QUERY_STRING", "")
        self.headers = environ
        length = int(environ.get("CONTENT_LENGTH") or 0)
        self.body = environ["wsgi.input"].read(length) if length else b""

    def json(self):
        try:
            data = json.loads(self.body or b"{}")
        except ValueError:
            return {}
        return data if isinstance(data, dict) else {}

    def token(self):
        value = self.headers.get("HTTP_AUTHORIZATION", "")
        return value[7:] if value.startswith("Bearer ") else ""


def text_field(data, name, limit):
    value = data.get(name)
    if isinstance(value, str) and 0 < len(value) <= limit:
        return value
    return None


def post_login(store, request):
    data = request.json()
    name, password = text_field(data, "name", 64), text_field(data, "password", 256)
    token = auth.login(store, name, password) if name and password else None
    if token is None:
        return 401, {"error": "invalid credentials"}
    return 200, {"token": token}


def list_notes(store, request, user_id):
    return 200, {"notes": [dict(row) for row in store.list_notes(user_id)]}


def create_note(store, request, user_id):
    data = request.json()
    title, body = text_field(data, "title", 200), text_field(data, "body", 10_000)
    if title is None or body is None:
        return 400, {"error": "title and body are required"}
    return 201, {"id": store.add_note(user_id, title, body)}


def get_note(store, request, user_id, note_id):
    note = store.get_note(user_id, int(note_id))
    if note is None:
        return 404, {"error": "not found"}
    return 200, dict(note)


ROUTES = [
    ("GET", re.compile(r"/notes"), list_notes),
    ("POST", re.compile(r"/notes"), create_note),
    ("GET", re.compile(r"/notes/(\d{1,18})"), get_note),
]


def dispatch(store, request):
    if request.method == "POST" and request.path == "/login":
        return post_login(store, request)
    for method, pattern, handler in ROUTES:
        match = pattern.fullmatch(request.path)
        if match and method == request.method:
            user_id = store.session_user(request.token())
            if user_id is None:
                return 401, {"error": "login required"}
            return handler(store, request, user_id, *match.groups())
    return 404, {"error": "not found"}


def create_app(store):
    def app(environ, start_response):
        status, payload = dispatch(store, Request(environ))
        body = json.dumps(payload).encode()
        start_response(
            f"{status} {HTTPStatus(status).phrase}",
            [("Content-Type", "application/json"), ("Content-Length", str(len(body)))],
        )
        return [body]

    return app


if __name__ == "__main__":
    make_server("127.0.0.1", 8000, create_app(Store("notes.db"))).serve_forever()
