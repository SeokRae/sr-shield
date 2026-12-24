import logging
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit

log = logging.getLogger("garden.web")

MAX_BODY = 8 * 1024
PUBLIC = {"/login", "/gate", "/theme.js"}

HEADERS = (
    ("Content-Security-Policy",
     "default-src 'self'; script-src 'self' https://widgets.example.org https://static.example.org; "
     "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"),
    ("Strict-Transport-Security", "max-age=31536000"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "same-origin"),
    ("Cache-Control", "no-store"),
)


class Request:
    def __init__(self, handler, app):
        parts = urlsplit(handler.path)
        self.method = handler.command
        self.path = parts.path
        self.query = {k: v[0] for k, v in parse_qs(parts.query).items()}
        self.headers = handler.headers
        self.address = handler.client_address[0]
        self.form = {}
        self.cookies = {}
        try:
            jar = SimpleCookie(handler.headers.get("Cookie", ""))
            self.cookies = {name: morsel.value for name, morsel in jar.items()}
        except CookieError:
            pass
        self.session = app.sessions.get(self.cookies.get("sid"))

    def number(self, source, name):
        value = source.get(name, "")
        if not (value.isascii() and value.isdigit() and len(value) <= 9):
            raise BadRequest(name)
        return int(value)


class Response:
    def __init__(self, status=200, body="", content_type="text/html; charset=utf-8"):
        self.status = status
        self.body = body.encode()
        self.headers = [("Content-Type", content_type)]

    def cookie(self, value):
        self.headers.append(("Set-Cookie", value))
        return self


class BadRequest(Exception):
    pass


def redirect(location):
    response = Response(303)
    response.headers.append(("Location", location))
    return response


def read_form(handler):
    length = handler.headers.get("Content-Length", "0")
    if not (length.isascii() and length.isdigit()) or int(length) > MAX_BODY:
        raise BadRequest("length")
    raw = handler.rfile.read(int(length)).decode("utf-8", "replace")
    return {k: v[0] for k, v in parse_qs(raw, max_num_fields=20).items()}


def dispatch(app, routes, request):
    route = routes.get((request.method, request.path))
    if route is None:
        return Response(404, "없는 주소입니다")
    if request.path not in PUBLIC and request.session is None:
        log.warning("unauthenticated path=%r address=%s", request.path, request.address)
        return redirect("/login")
    return route(app, request)


def make_handler(app, routes):
    class Handler(BaseHTTPRequestHandler):
        timeout = 10

        def version_string(self):
            return "garden"

        def log_message(self, format, *args):
            pass

        def serve(self):
            try:
                request = Request(self, app)
                if request.method == "POST":
                    request.form = read_form(self)
                response = dispatch(app, routes, request)
            except (BadRequest, ValueError) as error:
                log.warning("rejected input type=%s path=%r", type(error).__name__, self.path)
                response = Response(400, "요청을 처리할 수 없습니다")
            except Exception as error:
                log.error("request failed type=%s path=%r", type(error).__name__, self.path)
                response = Response(500, "잠시 뒤에 다시 시도해 주세요")
            self.send_response(response.status)
            for name, value in (*HEADERS, *response.headers):
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(response.body)))
            self.end_headers()
            self.wfile.write(response.body)

        do_GET = serve
        do_POST = serve

    return Handler
