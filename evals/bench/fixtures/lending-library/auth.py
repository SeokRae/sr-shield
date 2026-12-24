import hashlib
import hmac
import re
import secrets

from web import text_field

ITERATIONS = 600_000
EMAIL = re.compile(r"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+")


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)


def post_member(store, request):
    data = request.json()
    name = text_field(data, "name", 64)
    password = text_field(data, "password", 256)
    email = text_field(data, "email", 254)
    if not EMAIL.fullmatch(email):
        raise ValueError("email")
    if store.find_member(name) is not None:
        return 409, {"error": "name taken"}
    salt = secrets.token_bytes(16)
    member_id = store.add_member(name, email, salt, hash_password(password, salt))
    return 201, {"id": member_id}


def post_login(store, request):
    data = request.json()
    name = text_field(data, "name", 64)
    password = text_field(data, "password", 256)
    member = store.find_member(name)
    if member is None or not hmac.compare_digest(
        member["password_hash"], hash_password(password, member["salt"])
    ):
        return 401, {"error": "invalid credentials"}
    token = secrets.token_urlsafe(32)
    store.add_session(token, member["id"])
    return 200, {"token": token}


def post_logout(store, request, member):
    store.delete_session(request.token())
    return 200, {"ok": True}
