import hashlib
import hmac
import secrets

import tokens

SESSION_SECONDS = 8 * 60 * 60


def hash_password(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)
    return f"{salt.hex()}${digest.hex()}"


def check_password(password, stored):
    salt, _ = stored.split("$", 1)
    return hmac.compare_digest(hash_password(password, bytes.fromhex(salt)), stored)


def session_token(user_id):
    return tokens.sign({"sub": user_id, "use": "session"}, SESSION_SECONDS)


def current_user(store, request):
    header = request.headers.get("Authorization") or ""
    scheme, _, value = header.partition(" ")
    if scheme != "Bearer":
        return None
    claims = tokens.read(value)
    if not claims:
        return None
    return store.user(claims["sub"])
