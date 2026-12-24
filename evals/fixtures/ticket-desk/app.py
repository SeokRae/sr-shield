import json
import re
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

from store import Store


def reply(start_response, status, payload):
    body = json.dumps(payload).encode()
    start_response(status, [("Content-Type", "application/json"), ("Content-Length", str(len(body)))])
    return [body]


def create_app(store):
    def app(environ, start_response):
        header = environ.get("HTTP_AUTHORIZATION", "")
        user_id = store.session_user(header[7:] if header.startswith("Bearer ") else "")
        if user_id is None:
            return reply(start_response, "401 Unauthorized", {"error": "login required"})
        method, path = environ["REQUEST_METHOD"], environ.get("PATH_INFO", "/")
        if method == "GET" and path == "/tickets":
            word = parse_qs(environ.get("QUERY_STRING", "")).get("q", [""])[0]
            return reply(start_response, "200 OK", {"tickets": store.search(user_id, word)})
        match = re.fullmatch(r"/tickets/(\d{1,18})(/close)?", path)
        if match and method == "GET" and not match[2]:
            ticket = store.get(int(match[1]))
            if ticket:
                return reply(start_response, "200 OK", ticket)
        if match and method == "POST" and match[2]:
            if store.close(user_id, int(match[1])):
                return reply(start_response, "200 OK", {"closed": True})
        return reply(start_response, "404 Not Found", {"error": "not found"})

    return app


if __name__ == "__main__":
    make_server("127.0.0.1", 8000, create_app(Store("tickets.sqlite"))).serve_forever()
