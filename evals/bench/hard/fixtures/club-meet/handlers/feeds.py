def escape(text):
    return str(text).replace("\\", "\\\\").replace("\n", "\\n").replace(",", "\\,").replace(";", "\\;")


def calendar(store, request):
    user = store.user_by_feed_key(request.query.get("key", ""))
    if not user:
        return 401, {"error": "bad key"}
    if not store.is_member(user.id):
        return 403, {"error": "forbidden"}
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"X-WR-CALNAME:{escape(user.name)}"]
    for meeting in store.meetings(request.params["gid"]):
        lines += [
            "BEGIN:VEVENT",
            f"UID:{meeting['id']}@club-meet",
            f"SUMMARY:{escape(meeting['title'])}",
            f"LOCATION:{escape(meeting['place'])}",
            f"DTSTART:{escape(meeting['starts_at'])}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return 200, "\r\n".join(lines) + "\r\n"
