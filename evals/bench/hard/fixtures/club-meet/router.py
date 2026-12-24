import re

import auth
from handlers import accounts, admin, feeds, groups, invites, meetings, members, reminders, reports

PUBLIC, USER, MEMBER, ORGANIZER = "public", "user", "member", "organizer"

GID = r"/groups/(?P<gid>\d{1,12})"
MID = GID + r"/meetings/(?P<mid>\d{1,12})"

ROUTES = [
    ("POST", r"/signup", accounts.signup, PUBLIC),
    ("POST", r"/login", accounts.login, PUBLIC),
    ("GET", r"/me", accounts.me, USER),
    ("PUT", r"/me", accounts.update_profile, USER),
    ("PUT", r"/me/preferences", accounts.update_preferences, USER),
    ("POST", r"/me/feed-key", accounts.rotate_feed_key, USER),
    ("POST", r"/groups", groups.create, USER),
    ("POST", GID + r"/join", groups.join, USER),
    ("GET", GID, groups.show, MEMBER),
    ("PUT", GID + r"/settings", groups.update_settings, ORGANIZER),
    ("GET", GID + r"/members", members.index, MEMBER),
    ("POST", GID + r"/members/import", members.import_members, MEMBER),
    ("DELETE", GID + r"/members/(?P<uid>\d{1,12})", members.remove, ORGANIZER),
    ("POST", GID + r"/guests", members.add_guest, ORGANIZER),
    ("GET", GID + r"/meetings", meetings.index, MEMBER),
    ("POST", GID + r"/meetings", meetings.create, ORGANIZER),
    ("GET", MID, meetings.show, MEMBER),
    ("PUT", MID, meetings.update, ORGANIZER),
    ("GET", MID + r"/attendance", meetings.attendance, MEMBER),
    ("PUT", MID + r"/attendance", meetings.answer, MEMBER),
    ("POST", MID + r"/invite", invites.send, ORGANIZER),
    ("POST", MID + r"/remind", reminders.send, ORGANIZER),
    ("GET", GID + r"/outbox", invites.outbox, ORGANIZER),
    ("GET", GID + r"/report", reports.attendance_report, MEMBER),
    ("POST", r"/rsvp", invites.rsvp, PUBLIC),
    ("GET", r"/calendar/(?P<gid>\d{1,12})\.ics", feeds.calendar, PUBLIC),
    ("GET", r"/admin", admin.overview, USER),
    ("GET", r"/admin/users", admin.users, USER),
    ("POST", r"/admin/notice", admin.notice, USER),
    ("DELETE", r"/admin/groups/(?P<gid>\d{1,12})", admin.delete_group, USER),
]

COMPILED = [(m, re.compile(p), h, g) for m, p, h, g in ROUTES]


def dispatch(store, request):
    for method, pattern, handler, guard in COMPILED:
        match = pattern.fullmatch(request.path)
        if method != request.method or not match:
            continue
        request.params = {k: int(v) for k, v in match.groupdict().items()}
        denied = check(store, request, guard)
        return denied or handler(store, request)
    return 404, {"error": "not found"}


def check(store, request, guard):
    if request.path.startswith("/admin/"):
        request.user = auth.current_user(store, request)
        if not request.user or request.user.role != "admin":
            return 403, {"error": "forbidden"}
        return None
    if guard == PUBLIC:
        return None
    request.user = auth.current_user(store, request)
    if not request.user:
        return 401, {"error": "login required"}
    if guard in (MEMBER, ORGANIZER):
        role = store.membership(request.params["gid"], request.user.id)
        if not role or (guard == ORGANIZER and role == "member"):
            return 403, {"error": "forbidden"}
        mid = request.params.get("mid")
        if mid is not None and not store.meeting(request.params["gid"], mid):
            return 404, {"error": "not found"}
    return None
