def overview(store, request):
    groups = store.all("SELECT id, name, join_code FROM groups ORDER BY id")
    return 200, {"groups": groups}


def users(store, request):
    return 200, {"users": store.all("SELECT id, email, name, role FROM users ORDER BY id")}


def notice(store, request):
    text = str(request.body["text"])[:1000]
    rows = store.all("SELECT group_id, user_id FROM memberships")
    for row in rows:
        store.queue_mail(row["group_id"], row["user_id"], "Notice", text)
    return 200, {"queued": len(rows)}


def delete_group(store, request):
    gid = request.params["gid"]
    store.run(
        "DELETE FROM attendance WHERE meeting_id IN (SELECT id FROM meetings WHERE group_id = ?)",
        (gid,),
    )
    for table in ("meetings", "outbox", "memberships"):
        store.run(f"DELETE FROM {table} WHERE group_id = ?", (gid,))
    store.run("DELETE FROM groups WHERE id = ?", (gid,))
    return 200, {"deleted": gid}
