from datetime import date, timedelta
from html import escape


def layout(title, body, scripts=""):
    return (
        "<!doctype html><html lang='ko'><head><meta charset='utf-8'>"
        f"<title>{escape(title)}</title><script src='/theme.js' defer></script>{scripts}</head>"
        f"<body><h1>{escape(title)}</h1>{body}</body></html>"
    )


def hidden(token):
    return f"<input type='hidden' name='token' value='{escape(token)}'>"


def login(token, message):
    return layout("회원 로그인", (
        f"<p>{escape(message)}</p><form method='post' action='/login'>{hidden(token)}"
        "<input name='name' autocomplete='username'>"
        "<input name='password' type='password' autocomplete='current-password'>"
        "<button>로그인</button></form>"
    ))


def gate(token, message):
    return layout("창고 태블릿", (
        f"<p>{escape(message)}</p><form method='post' action='/gate'>{hidden(token)}"
        "<input name='number' inputmode='numeric' placeholder='회원 번호'>"
        "<input name='pin' type='password' inputmode='numeric' maxlength='4'>"
        "<button>들어가기</button></form>"
    ))


def chart_scripts():
    return (
        "<script src='https://static.example.org/minichart/3.2.1/minichart.min.js' "
        "integrity='sha384-9vQm2Lr7xTn4Kd8sHb1cWq5yZf0aJp3uEg6iOt2NhVxR7MkDl4CwBz8AeSj1UyPo' "
        "crossorigin='anonymous' defer></script>"
    )


def calendar_scripts():
    return "<script src='https://widgets.example.org/calendar/latest/embed.js' defer></script>"


def plot(member, plants, token):
    rows = []
    for plant in plants:
        following = date.fromisoformat(plant["planted_on"]) + timedelta(days=plant["water_every"])
        rows.append(
            f"<li>{escape(plant['species'])}: 다음 물 주기 {following.isoformat()}"
            f"<p>{escape(str(plant['advice']))}</p></li>"
        )
    return layout(f"{member['plot_code']} 칸", (
        f"<form method='post' action='/plot/note'>{hidden(token)}"
        f"<textarea name='note' maxlength='500'>{escape(member['note'])}</textarea><button>저장</button></form>"
        f"<ul>{''.join(rows)}</ul>"
        f"<form method='post' action='/plot/plants'>{hidden(token)}<input name='species'><button>작물 추가</button></form>"
        f"<form method='post' action='/theme'>{hidden(token)}<select name='theme'>"
        "<option value='light'>밝게</option><option value='dark'>어둡게</option></select><button>적용</button></form>"
        f"<form method='post' action='/logout'>{hidden(token)}<button>로그아웃</button></form>"
        "<div data-chart='water'></div>"
    ), chart_scripts())


def shift_row(shift, member_id, token):
    label = f"{escape(shift['day'])} {escape(shift['slot'])}"
    if shift["member_id"] is None:
        return (
            f"<li>{label}<form method='post' action='/shifts/take'>{hidden(token)}"
            f"<input type='hidden' name='id' value='{shift['id']}'><button>맡기</button></form></li>"
        )
    if shift["member_id"] == member_id:
        return f"<li>{label} <a href='/shifts/drop?id={shift['id']}'>내려놓기</a></li>"
    return f"<li>{label} (배정됨)</li>"


def shifts(member, rows, token):
    checked = " checked" if member["reminders"] else ""
    items = "".join(shift_row(row, member["id"], token) for row in rows)
    return layout("물 주기 당번", (
        f"<ul>{items}</ul><form method='post' action='/reminders'>"
        f"<label><input type='checkbox' name='enabled'{checked}>당번 알림 받기</label><button>저장</button></form>"
        "<div data-calendar='shifts'></div>"
    ), calendar_scripts())


def forecast(days):
    items = "".join(
        f"<li>{day.isoformat()}: {'물 주기 생략' if rain >= 10 else '물 주기 필요'} ({rain:.0f}mm)</li>"
        for day, rain in days
    )
    return layout("이번 주 예보", f"<ul>{items}</ul>")
