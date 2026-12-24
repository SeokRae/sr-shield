import hashlib
import hmac
import secrets
import threading
import time

PER_MEMBER = 5
FORM_KEY = secrets.token_bytes(32)


class Session:
    def __init__(self, member_id, lifetime):
        self.member_id = member_id
        self.csrf = secrets.token_urlsafe(32)
        self.expires = time.time() + lifetime


class Sessions:
    def __init__(self):
        self.items = {}
        self.lock = threading.Lock()

    def create(self, member_id, lifetime):
        sid = secrets.token_urlsafe(32)
        with self.lock:
            now = time.time()
            for key in [k for k, s in self.items.items() if s.expires < now]:
                del self.items[key]
            owned = [k for k, s in self.items.items() if s.member_id == member_id]
            for key in owned[: max(0, len(owned) - PER_MEMBER + 1)]:
                del self.items[key]
            self.items[sid] = Session(member_id, lifetime)
        return sid

    def get(self, sid):
        with self.lock:
            session = self.items.get(sid)
            if session is None or session.expires < time.time():
                return None
            return session

    def drop(self, sid):
        with self.lock:
            self.items.pop(sid, None)


def session_cookie(sid, lifetime):
    return f"sid={sid}; Path=/; SameSite=Lax; Max-Age={lifetime}"


def form_token(nonce):
    return hmac.new(FORM_KEY, nonce.encode(), hashlib.sha256).hexdigest()


def anonymous_token_ok(request):
    nonce = request.cookies.get("__Host-form", "")
    sent = request.form.get("token", "")
    return bool(nonce) and hmac.compare_digest(form_token(nonce).encode(), sent.encode())


def member_token_ok(request):
    sent = request.form.get("token", "")
    return hmac.compare_digest(request.session.csrf.encode(), sent.encode())
