import hashlib
import hmac
import secrets

ITERATIONS = 100_000


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)


def register(store, name, password):
    salt = secrets.token_bytes(16)
    return store.add_user(name, salt, hash_password(password, salt))


def login(store, name, password):
    user = store.find_user(name)
    if user is None or not hmac.compare_digest(user["password_hash"], hash_password(password, user["salt"])):
        return None
    token = secrets.token_urlsafe(32)
    store.add_session(token, user["id"])
    return token
