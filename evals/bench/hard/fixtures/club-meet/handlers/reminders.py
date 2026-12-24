from types import SimpleNamespace


def compose(template, group, meeting, member):
    return template.format(group=group, meeting=meeting, member=member)


def send(store, request):
    gid, mid = request.params["gid"], request.params["mid"]
    group = SimpleNamespace(**store.group(gid))
    meeting = SimpleNamespace(**store.meeting(gid, mid))
    count = 0
    for person in store.members(gid, "name"):
        member = store.user(person["id"])
        text = compose(group.reminder_text, group, meeting, member)
        store.queue_mail(gid, member.id, f"Reminder: {meeting.title}", text)
        count += 1
    return 200, {"queued": count}
