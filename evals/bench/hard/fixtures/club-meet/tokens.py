import base64
import hashlib
import hmac
import json
import os
import time

SECRET = os.environ["APP_SECRET"].encode()


def _encode(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _decode(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _mac(body):
    return _encode(hmac.new(SECRET, body.encode(), hashlib.sha256).digest())


def sign(claims, ttl):
    body = _encode(json.dumps({**claims, "exp": int(time.time()) + ttl}).encode())
    return f"{body}.{_mac(body)}"


def read(token):
    body, _, mac = token.partition(".")
    if not body or not hmac.compare_digest(mac.encode(), _mac(body).encode()):
        return None
    claims = json.loads(_decode(body))
    if claims["exp"] < time.time():
        return None
    return claims
