import logging

import pages
from sessions import member_token_ok
from web import BadRequest, Response, redirect

log = logging.getLogger("garden.plot")

THEMES = ("light", "dark")

THEME_SCRIPT = """
const found = document.cookie.split("; ").find((c) => c.startsWith("__Host-theme="));
document.documentElement.dataset.theme = found ? found.split("=")[1] : "light";
"""


def refused(request):
    log.warning("token mismatch member=%d path=%r", request.session.member_id, request.path)
    return Response(403, "화면을 새로 열어 주세요")


def plot_page(app, request):
    member = app.store.member(request.session.member_id)
    plants = app.store.plants(member["id"])
    return Response(200, pages.plot(member, plants, request.session.csrf))


def save_note(app, request):
    if not member_token_ok(request):
        return refused(request)
    note = request.form.get("note", "")
    if len(note) > 500:
        raise BadRequest("note")
    app.store.save_note(request.session.member_id, note)
    return redirect("/")


def shift_page(app, request):
    member_id = request.session.member_id
    member = app.store.member(member_id)
    return Response(200, pages.shifts(member, app.store.upcoming_shifts(), request.session.csrf))


def take_shift(app, request):
    if not member_token_ok(request):
        return refused(request)
    shift_id = request.number(request.form, "id")
    if not app.store.take_shift(shift_id, request.session.member_id):
        return Response(409, "이미 다른 회원이 맡았습니다")
    log.info("shift taken shift=%d member=%d", shift_id, request.session.member_id)
    return redirect("/shifts")


def drop_shift(app, request):
    shift_id = request.number(request.query, "id")
    if app.store.drop_shift(shift_id, request.session.member_id):
        log.info("shift dropped shift=%d member=%d", shift_id, request.session.member_id)
    return redirect("/shifts")


def set_reminders(app, request):
    if request.headers.get("Origin") != app.origin:
        log.warning("origin mismatch member=%d", request.session.member_id)
        return Response(403, "허용하지 않는 출처입니다")
    enabled = request.form.get("enabled") == "on"
    app.store.set_reminders(request.session.member_id, enabled)
    return redirect("/shifts")


def set_theme(app, request):
    if not member_token_ok(request):
        return refused(request)
    theme = request.form.get("theme", "")
    if theme not in THEMES:
        raise BadRequest("theme")
    return redirect("/").cookie(f"__Host-theme={theme}; Path=/; Secure; SameSite=Lax; Max-Age=31536000")


def theme_script(app, request):
    return Response(200, THEME_SCRIPT, "text/javascript; charset=utf-8")
