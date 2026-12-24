import hmac

import security

BLOCKED_WORDS = ("password", "__")


def create(store, request):
    name = str(request.body["name"])[:80]
    group_id = store.run(
        "INSERT INTO groups (name, join_code) VALUES (?, ?)", (name, security.join_code())
    )
    store.set_membership(group_id, request.user.id, "organizer")
    return 201, {"id": group_id, "join_code": store.group(group_id)["join_code"]}


def join(store, request):
    group = store.group(request.params["gid"])
    code = str(request.body.get("code", ""))
    if not group or not hmac.compare_digest(code.encode(), group["join_code"].encode()):
        return 403, {"error": "wrong code"}
    if not store.membership(group["id"], request.user.id):
        store.set_membership(group["id"], request.user.id, "member")
    return 200, {"joined": group["id"]}


def show(store, request):
    group = store.group(request.params["gid"])
    return 200, {"id": group["id"], "name": group["name"]}


def update_settings(store, request):
    subject = str(request.body["invite_subject"])[:200]
    text = str(request.body["reminder_text"])[:1000]
    if any(word in subject + text for word in BLOCKED_WORDS):
        return 400, {"error": "not allowed"}
    store.run(
        "UPDATE groups SET invite_subject = ?, reminder_text = ? WHERE id = ?",
        (subject, text, request.params["gid"]),
    )
    return 200, {"saved": True}
