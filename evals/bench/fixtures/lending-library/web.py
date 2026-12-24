import json
from urllib.parse import parse_qs

MAX_BODY = 64 * 1024


class Request:
    def __init__(self, environ):
        self.method = environ["REQUEST_METHOD"]
        self.path = environ.get("PATH_INFO", "/")
        self.query = parse_qs(environ.get("QUERY_STRING", ""))
        self.environ = environ

    def json(self):
        length = int(self.environ.get("CONTENT_LENGTH") or 0)
        if not 0 <= length <= MAX_BODY:
            raise ValueError("body too large")
        data = json.loads(self.environ["wsgi.input"].read(length) or b"{}")
        if not isinstance(data, dict):
            raise ValueError("object expected")
        return data

    def param(self, name, default=""):
        return self.query.get(name, [default])[0]

    def token(self):
        value = self.environ.get("HTTP_AUTHORIZATION", "")
        return value[7:] if value.startswith("Bearer ") else ""


def text_field(data, name, limit):
    value = data.get(name)
    if isinstance(value, str) and 0 < len(value) <= limit:
        return value
    raise ValueError(name)


def id_field(data, name):
    value = data.get(name)
    if isinstance(value, int) and not isinstance(value, bool) and 0 < value < 2**62:
        return value
    raise ValueError(name)
