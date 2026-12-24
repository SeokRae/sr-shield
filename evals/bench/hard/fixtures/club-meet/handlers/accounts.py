import auth
import security

PROTECTED = {"id", "role", "email", "password_hash", "feed_key"}
SORT_CHOICES = ("name", "attended DESC", "attended DESC, name")


def public_view(user):
    return {"id": user.id, "name": user.name, "bio": user.bio, "phone": user.phone}


def signup(store, request):
    email = str(request.body["email"]).strip().lower()
    password = str(request.body["password"])
    if len(password) < 10 or store.user_by_email(email):
        return 400, {"error": "cannot sign up"}
    name = str(request.body.get("name", email.split("@")[0]))[:80]
    user_id = store.add_user(email, name, auth.hash_password(password), security.strong_key())
    return 201, {"id": user_id}


def login(store, request):
    user = store.user_by_email(str(request.body["email"]).strip().lower())
    if not user or not auth.check_password(str(request.body["password"]), user.password_hash):
        return 401, {"error": "wrong email or password"}
    return 200, {"token": auth.session_token(user.id)}


def me(store, request):
    user = request.user
    return 200, {**public_view(user), "email": user.email, "feed_key": user.feed_key}


def update_profile(store, request):
    fields = {k: str(v)[:500] for k, v in request.body.items() if k not in PROTECTED}
    store.save_user(request.user.id, fields)
    return 200, public_view(store.user(request.user.id))


def update_preferences(store, request):
    sort = str(request.body.get("sort", "name")).strip()
    if sort not in SORT_CHOICES:
        return 400, {"error": "unknown sort"}
    store.save_user(request.user.id, {"sort_pref": sort})
    return 200, {"sort": sort}


def rotate_feed_key(store, request):
    key = security.strong_key()
    store.save_user(request.user.id, {"feed_key": key})
    return 200, {"feed_key": key}
