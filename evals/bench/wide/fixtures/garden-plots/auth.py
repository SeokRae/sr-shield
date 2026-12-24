import hashlib
import hmac
import logging
import secrets
import threading
import time

import pages
from sessions import anonymous_token_ok, form_token, member_token_ok, session_cookie
from web import Response, redirect

log = logging.getLogger("garden.auth")

WEB_LIFETIME = 8 * 3600
GATE_LIFETIME = 30 * 60
WINDOW = 15 * 60


def hash_secret(secret, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(secret.encode(), salt=salt, n=2**14, r=8, p=5)
    return salt.hex() + ":" + digest.hex()


def matches(secret, stored):
    salt = bytes.fromhex(stored.split(":")[0])
    return hmac.compare_digest(hash_secret(secret, salt), stored)


DECOY = hash_secret(secrets.token_urlsafe(16))


class Throttle:
    def __init__(self):
        self.hits = {}
        self.lock = threading.Lock()

    def allow(self, key, limit):
        now = time.time()
        with self.lock:
            for old in [k for k, v in self.hits.items() if v[-1] < now - WINDOW]:
                del self.hits[old]
            recent = [t for t in self.hits.get(key, []) if t > now - WINDOW]
            if len(recent) >= limit:
                return False
            self.hits[key] = recent + [now]
            return True

    def clear(self, key):
        with self.lock:
            self.hits.pop(key, None)


def anonymous_page(render, status=200, message=""):
    nonce = secrets.token_urlsafe(24)
    response = Response(status, render(form_token(nonce), message))
    return response.cookie(f"__Host-form={nonce}; Path=/; Secure; HttpOnly; SameSite=Strict")


def start_session(app, request, member_id, lifetime):
    app.sessions.drop(request.cookies.get("sid"))
    sid = app.sessions.create(member_id, lifetime)
    return redirect("/").cookie(session_cookie(sid, lifetime))


def login_form(app, request):
    return anonymous_page(pages.login)


def login(app, request):
    if not anonymous_token_ok(request):
        log.warning("login form token mismatch address=%s", request.address)
        return anonymous_page(pages.login, 403, "화면을 새로 열어 주세요")
    name = request.form.get("name", "").strip().lower()[:80]
    password = request.form.get("password", "")[:200]
    account_key = ("account", name)
    if not app.throttle.allow(("address", request.address), 30) or not app.throttle.allow(account_key, 5):
        log.warning("login throttled name=%r address=%s", name, request.address)
        return anonymous_page(pages.login, 429, "잠시 뒤에 다시 시도해 주세요")
    member = app.store.member_by_name(name)
    stored = member["password_hash"] if member else DECOY
    if not matches(password, stored) or member is None:
        log.warning("login failed name=%r address=%s", name, request.address)
        return anonymous_page(pages.login, 401, "이름이나 비밀번호가 맞지 않습니다")
    app.throttle.clear(account_key)
    log.info("login ok member=%d address=%s", member["id"], request.address)
    return start_session(app, request, member["id"], WEB_LIFETIME)


def gate_form(app, request):
    return anonymous_page(pages.gate)


def gate(app, request):
    if not anonymous_token_ok(request):
        log.warning("gate form token mismatch address=%s", request.address)
        return anonymous_page(pages.gate, 403, "화면을 새로 열어 주세요")
    number = request.number(request.form, "number")
    pin = request.form.get("pin", "")[:4]
    member = app.store.member_by_number(number)
    stored = member["pin_hash"] if member else DECOY
    if not matches(pin, stored) or member is None:
        log.warning("gate failed number=%d address=%s", number, request.address)
        return anonymous_page(pages.gate, 401, "번호나 PIN이 맞지 않습니다")
    log.info("gate ok member=%d address=%s", member["id"], request.address)
    return start_session(app, request, member["id"], GATE_LIFETIME)


def logout(app, request):
    if not member_token_ok(request):
        log.warning("logout token mismatch member=%d", request.session.member_id)
        return Response(403, "화면을 새로 열어 주세요")
    app.sessions.drop(request.cookies.get("sid"))
    log.info("logout member=%d", request.session.member_id)
    return redirect("/login")
