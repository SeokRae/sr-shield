import random
import secrets
import string
import time

ALPHABET = string.ascii_letters + string.digits


def join_code():
    return secrets.token_urlsafe(12)


def strong_key(length=32):
    generator = random.Random(int(time.time()))
    return "".join(generator.choice(ALPHABET) for _ in range(length))
