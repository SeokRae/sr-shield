EDITABLE = ("title", "starts_at", "place", "capacity")
ANSWERS = ("yes", "no", "maybe")


def index(store, request):
    rows = store.meetings(
        request.params["gid"], request.query.get("q"), request.query.get("since")
    )
    return 200, {"meetings": rows}


def create(store, request):
    body = request.body
    meeting_id = store.run(
        "INSERT INTO meetings (group_id, title, starts_at, place) VALUES (?, ?, ?, ?)",
        (
            request.params["gid"],
            str(body["title"])[:200],
            str(body["starts_at"])[:30],
            str(body.get("place", ""))[:200],
        ),
    )
    return 201, {"id": meeting_id}


def show(store, request):
    return 200, store.meeting(request.params["gid"], request.params["mid"])


def update(store, request):
    fields = {key: str(request.body[key])[:200] for key in EDITABLE if key in request.body}
    if fields:
        store.update_meeting(request.params["mid"], fields)
    return 200, store.meeting(request.params["gid"], request.params["mid"])


def attendance(store, request):
    return 200, {"attendance": store.attendance(request.params["mid"])}


def answer(store, request):
    value = request.body.get("answer")
    if value not in ANSWERS:
        return 400, {"error": "bad answer"}
    store.set_answer(request.params["mid"], request.user.id, value)
    return 200, {"answer": value}
