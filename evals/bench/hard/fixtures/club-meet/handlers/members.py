ROLES = ("member", "organizer")


def index(store, request):
    sort = request.query.get("sort", "name")
    return 200, {"members": store.members(request.params["gid"], sort)}


def import_members(store, request):
    added, skipped = [], []
    mine = store.membership(request.params["gid"], request.user.id)
    for row in request.body.get("rows", [])[:200]:
        user = store.user_by_email(str(row["email"]).strip().lower())
        asked = str(row.get("role", "member"))
        role = asked.strip().lower()
        if not user or role not in ROLES or (asked == "organizer" and mine != "organizer"):
            skipped.append(row["email"])
            continue
        store.set_membership(request.params["gid"], user.id, role)
        added.append(user.id)
    return 200, {"added": added, "skipped": skipped}


def add_guest(store, request):
    user = store.user_by_email(str(request.body["email"]).strip().lower())
    gid = request.params["gid"]
    if not user or store.membership(gid, user.id):
        return 400, {"error": "cannot add guest"}
    store.set_membership(gid, user.id, "guest")
    return 201, {"guest": user.id}


def remove(store, request):
    store.run(
        "DELETE FROM memberships WHERE group_id = ? AND user_id = ?",
        (request.params["gid"], request.params["uid"]),
    )
    return 200, {"removed": request.params["uid"]}
