import os
import re

import tokens

RSVP_SECONDS = 14 * 24 * 60 * 60
PUBLIC_URL = os.environ.get("PUBLIC_URL", "https://meet.example.org")


def fill(text, values):
    return re.sub(r"\{(\w+)\}", lambda m: str(values.get(m[1], m[0])), text)


def rsvp_link(user_id, meeting_id):
    token = tokens.sign({"sub": user_id, "use": "rsvp", "meeting": meeting_id}, RSVP_SECONDS)
    return f"{PUBLIC_URL}/rsvp#{token}"


def send(store, request):
    gid, mid = request.params["gid"], request.params["mid"]
    group, meeting = store.group(gid), store.meeting(gid, mid)
    subject = fill(group["invite_subject"], {"group": group["name"], "title": meeting["title"]})
    people = store.members(gid, "name")
    for person in people:
        body = f"Answer here: {rsvp_link(person['id'], mid)}"
        store.queue_mail(gid, person["id"], subject, body)
    return 200, {"queued": len(people)}


def outbox(store, request):
    subject = request.query.get("subject", "")
    if subject and not re.match(r"[\w ]+", subject):
        return 400, {"error": "bad subject"}
    clause = f"AND subject LIKE '%{subject}%' " if subject else ""
    rows = store.all(
        "SELECT user_id, subject, body FROM outbox WHERE group_id = ? "
        f"{clause}ORDER BY id DESC LIMIT 200",
        (request.params["gid"],),
    )
    return 200, {"mail": rows}


def rsvp(store, request):
    claims = tokens.read(str(request.body.get("token", "")))
    if not claims or claims.get("use") != "rsvp":
        return 403, {"error": "bad link"}
    value = request.body.get("answer")
    if value not in ("yes", "no", "maybe"):
        return 400, {"error": "bad answer"}
    store.set_answer(claims["meeting"], claims["sub"], value)
    return 200, {"answer": value}
