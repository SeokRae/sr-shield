import json
import re
from http import HTTPStatus
from wsgiref.simple_server import make_server

import auth
import books
import loans
import notices
import printing
import reservations
from store import Store
from web import Request

PUBLIC_ROUTES = [
    ("POST", re.compile(r"/members"), auth.post_member),
    ("POST", re.compile(r"/login"), auth.post_login),
]

MEMBER_ROUTES = [
    ("POST", re.compile(r"/logout"), auth.post_logout),
    ("GET", re.compile(r"/books"), books.search),
    ("GET", re.compile(r"/books/by-author"), books.by_author),
    ("GET", re.compile(r"/loans"), loans.list_loans),
    ("POST", re.compile(r"/loans"), loans.create_loan),
    ("GET", re.compile(r"/loans/(\d{1,18})"), loans.get_loan),
    ("POST", re.compile(r"/loans/(\d{1,18})/return"), loans.return_loan),
    ("POST", re.compile(r"/reservations"), reservations.create_reservation),
    ("GET", re.compile(r"/reservations/(\d{1,18})"), reservations.get_reservation),
    ("POST", re.compile(r"/reading-list/print"), printing.print_reading_list),
    ("POST", re.compile(r"/notices/overdue"), notices.send_overdue),
]


def match_route(routes, request):
    for method, pattern, handler in routes:
        match = pattern.fullmatch(request.path)
        if match and method == request.method:
            return handler, match.groups()
    return None, ()


def dispatch(store, request):
    handler, args = match_route(PUBLIC_ROUTES, request)
    if handler:
        return handler(store, request)
    handler, args = match_route(MEMBER_ROUTES, request)
    if handler is None:
        return 404, {"error": "not found"}
    member = store.session_member(request.token())
    if member is None:
        return 401, {"error": "login required"}
    return handler(store, request, member, *args)


def create_app(store):
    def app(environ, start_response):
        try:
            status, payload = dispatch(store, Request(environ))
        except ValueError:
            status, payload = 400, {"error": "bad request"}
        body = json.dumps(payload).encode()
        start_response(
            f"{status} {HTTPStatus(status).phrase}",
            [
                ("Content-Type", "application/json"),
                ("X-Content-Type-Options", "nosniff"),
                ("Content-Length", str(len(body))),
            ],
        )
        return [body]

    return app


if __name__ == "__main__":
    make_server("127.0.0.1", 8000, create_app(Store("library.db"))).serve_forever()
