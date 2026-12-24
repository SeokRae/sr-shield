import json
import logging
import urllib.request
from datetime import date
from urllib.parse import urlencode

import pages
from sessions import member_token_ok
from web import BadRequest, Response, redirect

log = logging.getLogger("garden.outside")

CARE_URL = "https://plants.example.org/v1/care"
WEATHER_URL = "https://weather.example.org/v1/daily?area=riverside"
LIMIT = 64 * 1024


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


opener = urllib.request.build_opener(NoRedirect)


def fetch_json(url):
    with opener.open(url, timeout=5) as reply:
        body = reply.read(LIMIT + 1)
    if len(body) > LIMIT:
        raise ValueError("reply too large")
    return json.loads(body)


def add_plant(app, request):
    if not member_token_ok(request):
        log.warning("token mismatch member=%d path=%r", request.session.member_id, request.path)
        return Response(403, "화면을 새로 열어 주세요")
    species = request.form.get("species", "").strip()
    if not 1 <= len(species) <= 60:
        raise BadRequest("species")
    try:
        care = fetch_json(CARE_URL + "?" + urlencode({"name": species}))
        interval = care["water_every_days"]
        advice = care["advice"]
    except (OSError, ValueError, KeyError, TypeError):
        log.warning("care lookup failed member=%d", request.session.member_id)
        return Response(502, "재배 정보를 받지 못했습니다")
    app.store.add_plant(request.session.member_id, species, date.today().isoformat(), interval, advice)
    return redirect("/")


def read_days(reply):
    days = reply["days"]
    if not isinstance(days, list) or not 1 <= len(days) <= 7:
        raise ValueError("days")
    result = []
    for entry in days:
        rain = entry["rain_mm"]
        if type(rain) not in (int, float) or not 0 <= rain <= 500:
            raise ValueError("rain_mm")
        result.append((date.fromisoformat(entry["date"]), float(rain)))
    return result


def forecast(app, request):
    try:
        days = read_days(fetch_json(WEATHER_URL))
    except (OSError, ValueError, KeyError, TypeError):
        log.warning("forecast unavailable")
        return Response(502, "예보를 받지 못했습니다")
    return Response(200, pages.forecast(days))
