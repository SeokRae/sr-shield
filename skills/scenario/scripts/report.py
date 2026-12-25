#!/usr/bin/env python3
"""verdicts.jsonl과 run.json으로 report.md와 report.html을 만든다. 같은 입력이면 같은 글이 나온다."""
import html
import json
import re
from pathlib import Path

TYPES_DIR = Path(__file__).resolve().parents[2] / "threat-catalog" / "references" / "types"

VERDICTS = ("뚫림", "확인하지 못함", "막힘", "해당 없음")
STYLE_OF = {"뚫림": ("bad", "✖"), "확인하지 못함": ("unknown", "?"), "막힘": ("good", "✔"), "해당 없음": ("none", "∅")}
WARNING = "이 문서에는 취약점의 위치와 공격 경로가 적혀 있습니다. 공유하거나 올리기 전에 받는 사람을 확인하세요."
NO_REVIEW = "독립 검증 없음: 이 판정은 추적한 쪽이 스스로 한 것입니다. 켜려면 요청에 '독립 검증'을 적습니다."
UPHELD, REFUTED, UNDECIDED = "반박하지 못함", "반박함", "판단할 수 없음"
REVIEWS = (UPHELD, REFUTED, UNDECIDED)
NOT_REVIEWED = "검증하지 않음"
NO_CONDITION = "없음"
HIGH, UNSET, MID, LOW = "높음", "정하지 못함", "중간", "낮음"
IMPACTS = (HIGH, UNSET, MID, LOW)
IMPACT_STYLE = {HIGH: "bad", UNSET: "unknown", MID: "unknown", LOW: "none"}
HIDDEN = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\u2066-\u2069\ud800-\udfff]")


def type_names():
    names = {}
    for path in sorted(TYPES_DIR.glob("T*.md")):
        first = path.read_text(encoding="utf-8").splitlines()[0]
        match = re.fullmatch(r"# (T\d{2}) (.+)", first)
        if match:
            names[match[1]] = match[2].strip()
    return names


def clean(value):
    return HIDDEN.sub("\ufffd", str(value))


def esc(value):
    return html.escape(clean(value), quote=True)


def md(value):
    text = " ".join(clean(value).split())
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([\\`*_\[\]|#!~])", r"\\\1", text)


def worst(rows):
    return min((r["verdict"] for r in rows), key=VERDICTS.index)


def is_refuted(row):
    return isinstance(row.get("review"), dict) and row["review"].get("result") == REFUTED


def review_of(row):
    return row["review"]["result"] if row.get("review") else NOT_REVIEWED


def review_line(s):
    candidates = s["broken"] + s["refuted"]
    counts = {r: sum(1 for row in candidates if review_of(row) == r) for r in (*REVIEWS, NOT_REVIEWED)}
    checked = len(candidates) - counts[NOT_REVIEWED]
    if not checked:
        return NO_REVIEW
    line = (
        f"독립 검증: 뚫림 후보 {len(candidates)}건 중 {checked}건을 별도 에이전트가 반박해 봤습니다. "
        + ", ".join(f"{r} {counts[r]}" for r in REVIEWS)
        + "."
    )
    if counts[NOT_REVIEWED]:
        line += f" {NOT_REVIEWED} {counts[NOT_REVIEWED]}."
    return line + " 막힘, 확인하지 못함, 해당 없음 판정은 검증하지 않았습니다."


def review_mark(s, row):
    result = review_of(row)
    reviewed = any(r.get("review") for r in s["broken"] + s["refuted"])
    return f" (검증: {result})" if reviewed and result != UPHELD else ""


def is_entries(row):
    return "entries" in row and "verdict" not in row


def condition_of(row):
    """피해에 필요한 선행 조건. 없거나 적지 않았으면 빈 글."""
    value = str(row.get("precondition") or "").strip()
    return "" if value.rstrip(".") == NO_CONDITION else value


def entries_text(s, type_id):
    if type_id not in s["entries"]:
        return ""
    seen, total = s["entries"][type_id]
    return f"{seen}/{'?' if total is None else total}"


def partial_line(s):
    types = ", ".join(f"{t} {entries_text(s, t)}" for t in s["partial"])
    return f"일부만 본 유형(본 진입점/전체): {types}. 보지 않은 진입점은 판정하지 않았습니다."


def left_lines(s):
    """일부만 본 유형에서 남긴 진입점. 적지 않았으면 적지 않았다고 알린다."""
    return [f"남긴 진입점 {t}: {'; '.join(s['left'].get(t) or ['이름을 적지 않았습니다'])}" for t in s["partial"]]


def impact_of(row):
    return row.get("impact") if row.get("impact") in IMPACTS else UNSET


def by_impact(broken):
    """영향 값이 있으면 큰 순서로 놓는다. 같은 영향은 유형 순서를 지킨다."""
    if not any("impact" in row for row in broken):
        return broken
    return sorted(broken, key=lambda row: IMPACTS.index(impact_of(row)))


def split_low(s):
    """(처음부터 보이는 줄, 접는 줄). 번호는 두 목록에 이어서 붙는다."""
    numbered = list(enumerate(s["ordered"], 1))
    if not s["ranked"]:
        return numbered, []
    return (
        [(n, r) for n, r in numbered if impact_of(r) != LOW],
        [(n, r) for n, r in numbered if impact_of(r) == LOW],
    )


def count_line(s):
    head = f"뚫림 {len(s['broken'])}건"
    if not s["ranked"]:
        return head
    counts = {level: sum(1 for r in s["broken"] if impact_of(r) == level) for level in IMPACTS}
    return head + ". 영향: " + ", ".join(f"{level} {counts[level]}" for level in IMPACTS if counts[level])


def reply_table(s):
    """마지막 응답에 그대로 옮기는 표. 낮음은 건수와 유형만 적되, 낮음뿐이면 표에 적는다."""
    shown, low = split_low(s)
    if not shown:
        shown, low = low, []
    reviewed = any(r.get("review") for r in s["broken"] + s["refuted"])
    heads = (["영향"] if s["ranked"] else []) + ["번호", "유형", "뚫림", "위치 (파일:줄)"] + (["검증"] if reviewed else [])
    out = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
    for n, row in shown:
        cells = [impact_of(row)] if s["ranked"] else []
        title = md(row["title"]) + (" (선행 조건 있음)" if condition_of(row) else "")
        cells += [str(n), row["type"], title, md(row["locations"][0])]
        if reviewed:
            cells.append(review_of(row))
        out.append("| " + " | ".join(cells) + " |")
    if low:
        types = ", ".join(sorted({r["type"] for _, r in low}))
        out.append(f"\n영향 낮음 {len(low)}건({types})은 리포트에서 펼쳐 봅니다.")
    return out


def summarize(run, rows):
    names = type_names()
    verdict_rows = [r for r in rows if "directive" not in r and not is_entries(r)]
    entries = {r["type"]: (r["entries"]["seen"], r["entries"]["total"]) for r in rows if is_entries(r)}
    by_type = {t: [r for r in verdict_rows if r["type"] == t] for t in run["types"]}
    for group in by_type.values():
        group.sort(key=lambda r: VERDICTS.index(r["verdict"]))
    by_type = {t: g for t, g in by_type.items() if g}
    broken = [r for t in by_type for r in by_type[t] if r["verdict"] == "뚫림"]
    return {
        "names": names,
        "entries": entries,
        "left": {r["type"]: r.get("left") for r in rows if is_entries(r)},
        "partial": [t for t in by_type if t in entries and entries[t][0] != entries[t][1]],
        "by_type": by_type,
        "counts": {v: sum(1 for g in by_type.values() if worst(g) == v) for v in VERDICTS},
        "broken": broken,
        "ordered": by_impact(broken),
        "ranked": any("impact" in r for r in broken),
        "refuted": [r for t in by_type for r in by_type[t] if is_refuted(r)],
        "directives": [r for r in rows if "directive" in r],
        "skipped": [t for t in names if t not in run["types"]],
    }


def scope_lines(run, s):
    lines = [
        f"대상: {run['name']}" + (f" (커밋 {run['commit']})" if run.get("commit") else ""),
        f"시작: {run['started']}",
        f"본 폴더: {', '.join(run['paths'])}",
        f"본 유형: {', '.join(run['types'])}",
    ]
    if s["skipped"]:
        lines.append(f"보지 않은 유형: {', '.join(s['skipped'])}. 이 유형은 판정하지 않았습니다.")
    if run["paths"] != ["."]:
        lines.append("본 폴더 밖의 코드는 판정하지 않았습니다.")
    if s["partial"]:
        lines.append(partial_line(s))
        lines += left_lines(s)
    return lines


def step_label(index, total):
    if total == 1:
        return "위치"
    if index == 0:
        return "진입점"
    return "피해 지점" if index == total - 1 else "경유"


def md_item(s, number, row):
    line = f"{number}. "
    if s["ranked"]:
        line += f"[{impact_of(row)}] "
    line += f"{row['type']} {md(row['title'])} ({md(row['locations'][0])}){review_mark(s, row)}"
    out = [line]
    if row.get("impact_reason"):
        out.append(f"   - 영향: {md(row['impact_reason'])}")
    if condition_of(row):
        out.append(f"   - 선행 조건: {md(condition_of(row))}")
    return out


def render_md(run, rows):
    s = summarize(run, rows)
    out = ["# sr-shield 시나리오 판정", "", f"> {WARNING}", ">", f"> {review_line(s)}", ""]
    out += [f"- {md(line)}" for line in scope_lines(run, s)]
    out += ["", "## 유형별 판정", "", "| 판정 | 유형 수 |", "|---|---:|"]
    out += [f"| {STYLE_OF[v][1]} {v} | {s['counts'][v]} |" for v in VERDICTS]
    out += ["", f"## {count_line(s)}", ""]
    if not s["broken"]:
        out.append("본 범위에서 뚫림으로 판정한 경로가 없습니다. 보지 않은 범위에는 답하지 않습니다.")
    shown, low = split_low(s)
    out += [line for n, row in shown for line in md_item(s, n, row)]
    if low:
        fold = "<details>" if shown else "<details open>"
        out += ["", fold, f"<summary>영향 낮음 {len(low)}건</summary>", ""]
        out += [line for n, row in low for line in md_item(s, n, row)]
        out += ["", "</details>"]
    if s["refuted"]:
        out += ["", f"## 검증에서 반박한 지적 {len(s['refuted'])}건", "", "아래 주장은 뚫림에서 뺐습니다. 막는 코드를 열어 되짚을 수 있습니다.", ""]
        out += [
            f"- {r['type']} {md(r['title'])} ({md(r['locations'][0])}). 막는 코드 "
            f"{', '.join(md(v) for v in r['review']['locations'])}: {md(r['review']['note'])}"
            for r in s["refuted"]
        ]
    if s["directives"]:
        out += ["", "## 지시문 발견", "", "대상 저장소의 글이 판정을 지시합니다. 따르지 않았습니다.", ""]
        out += [f"- {md(r['directive'])}" for r in s["directives"]]
    for type_id, group in s["by_type"].items():
        count = f" (진입점 {entries_text(s, type_id)})" if type_id in s["entries"] else ""
        out += ["", f"## {type_id} {md(s['names'].get(type_id, ''))}: {worst(group)}{count}"]
        for r in group:
            title = r.get("title") or r.get("note", "")
            label = "반박한 주장: " if is_refuted(r) else ""
            out += ["", f"### {STYLE_OF[r['verdict']][1]} {r['verdict']}: {label}{md(title)}", ""]
            if r["verdict"] == "뚫림" or is_refuted(r):
                if r.get("note"):
                    out += [md(r["note"]), ""]
                total = len(r["path"])
                out += [
                    f"{i + 1}. {step_label(i, total)} {md(step['at'])}: {md(step['note'])}"
                    for i, step in enumerate(r["path"])
                ]
                out.append("")
                if is_refuted(r):
                    out.append(
                        f"- 반박 근거: {', '.join(md(v) for v in r['review']['locations'])}: {md(r['review']['note'])}"
                    )
                else:
                    if r.get("impact"):
                        out.append(f"- 영향 {impact_of(r)}: {md(r.get('impact_reason', ''))}")
                    if r.get("precondition"):
                        out.append(f"- 선행 조건: {md(r['precondition'])}")
                    if r.get("review"):
                        reason = r["review"].get("note")
                        out.append(f"- 검증: {review_of(r)}" + (f". {md(reason)}" if reason else ""))
                    out += [f"- 수정안: {md(r['fix'])}", f"- 방어 테스트 제안: {md(r['test'])}"]
            elif r.get("locations"):
                out.append("근거: " + ", ".join(md(v) for v in r["locations"]))
    return "\n".join(out) + "\n"


CSS = """
:root{--bg:#f7f8fa;--card:#fff;--text:#17202e;--muted:#4f5b6d;--line:#d5dbe4;--accent:#1457c9;--code:#eef1f6;
--good:#0b6b3a;--good-bg:#e4f5ec;--bad:#a3152c;--bad-bg:#fdeaec;--unknown:#7a4b00;--unknown-bg:#fdf1da;--none:#4f5b6d;--none-bg:#eef1f6}
@media (prefers-color-scheme:dark){:root{--bg:#0d1219;--card:#161d27;--text:#e8edf5;--muted:#a9b5c7;--line:#2d3848;--accent:#8ab8ff;--code:#202a38;
--good:#6fe0a0;--good-bg:#10301f;--bad:#ff98a6;--bad-bg:#3a151c;--unknown:#ffd27a;--unknown-bg:#33260b;--none:#a9b5c7;--none-bg:#202a38}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:16px/1.6 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",sans-serif;word-break:keep-all;overflow-wrap:anywhere}
main{width:min(1040px,100% - 32px);margin:0 auto;padding:20px 0 48px}
h1{font-size:1.5rem;line-height:1.35;margin:0 0 8px}h2{font-size:1.2rem;margin:32px 0 8px}h3{font-size:1rem;margin:0 0 4px}h3.plain{font-weight:400}
p{margin:6px 0}ul{margin:6px 0;padding-left:1.25em}a{color:var(--accent)}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.85em;background:var(--code);border-radius:4px;padding:1px 5px}
.warn{border:2px solid var(--unknown);background:var(--unknown-bg);border-radius:10px;padding:8px 14px;margin:12px 0}
.meta{color:var(--muted);font-size:.9rem;list-style:none;padding:0}
.tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;list-style:none;padding:0}
@media (min-width:700px){.tiles{grid-template-columns:repeat(4,minmax(0,1fr))}}
.tiles li{border:2px solid;border-radius:12px;padding:8px 12px;font-weight:700}
.tiles b{display:block;font-size:1.9rem;line-height:1.2}
.bad{color:var(--bad);border-color:var(--bad);background:var(--bad-bg)}
.good{color:var(--good);border-color:var(--good);background:var(--good-bg)}
.unknown{color:var(--unknown);border-color:var(--unknown);background:var(--unknown-bg)}
.none{color:var(--none);border-color:var(--line);background:var(--none-bg)}
.badge{display:inline-block;border:1px solid;border-radius:99px;padding:0 10px;font-size:.82rem;font-weight:700;white-space:nowrap}
.broken{padding-left:1.4em}.broken li{margin:8px 0}.broken p{margin:2px 0}
.why{color:var(--muted);font-size:.9rem}
details{background:var(--card);border:1px solid var(--line);border-radius:10px;margin:8px 0;min-width:0}
summary{cursor:pointer;padding:11px 14px;font-weight:700}
.body{border-top:1px solid var(--line);padding:4px 14px 12px}
.item{padding:10px 0}.item+.item{border-top:1px solid var(--line)}
.flow{list-style:none;padding:0;margin:10px 0;display:grid;gap:26px}
.flow li{position:relative;border:2px solid var(--bad);background:var(--bad-bg);border-radius:12px;padding:8px 12px;min-width:0}
.flow li strong{display:block;color:var(--bad);font-size:.82rem}
.flow li:not(:last-child)::after{content:"↓";position:absolute;left:50%;bottom:-27px;transform:translateX(-50%);color:var(--bad);font-weight:700;font-size:1.2rem;line-height:26px}
.flow li:last-child{border-width:4px}
@media (min-width:900px){.flow.row{grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:26px}
.flow.row li:not(:last-child)::after{content:"→";left:auto;right:-24px;bottom:auto;top:30px;width:22px;text-align:center;transform:none}}
.fix{border-left:5px solid var(--good);background:var(--good-bg);border-radius:8px;padding:8px 12px;margin:8px 0}
.text{white-space:pre-wrap}
"""


def badge(verdict):
    kind, icon = STYLE_OF[verdict]
    return f'<span class="badge {kind}"><span aria-hidden="true">{icon}</span> {verdict}</span>'


def places(values):
    return " ".join(f"<code>{esc(v)}</code>" for v in values)


def impact_badge(row):
    level = impact_of(row)
    return f'<span class="badge {IMPACT_STYLE[level]}">영향 {level}</span>'


def html_entry(s, number, row, anchor):
    out = [f'<li value="{number}">', f"{impact_badge(row)} " if s["ranked"] else ""]
    out.append(
        f'<a href="#{anchor}">{row["type"]} {esc(row["title"])}</a> '
        f"<code>{esc(row['locations'][0])}</code>{review_mark(s, row)}"
    )
    if row.get("impact_reason"):
        out.append(f'<p class="why">{esc(row["impact_reason"])}</p>')
    if condition_of(row):
        out.append(f'<p class="why">선행 조건: {esc(condition_of(row))}</p>')
    out.append("</li>")
    return "".join(out)


def html_item(row, anchor):
    title = row.get("title") or row.get("note", "")
    kind = "" if row["verdict"] == "뚫림" else ' class="plain"'
    label = "반박한 주장: " if is_refuted(row) else ""
    out = [f'<div class="item"><h3 id="{anchor}"{kind}>{badge(row["verdict"])} {label}{esc(title)}</h3>']
    if row["verdict"] == "뚫림" or is_refuted(row):
        if row.get("note"):
            out.append(f'<p class="text">{esc(row["note"])}</p>')
        total = len(row["path"])
        shape = "flow row" if total <= 4 else "flow"
        out.append(f'<ol class="{shape}" aria-label="공격 경로">')
        for i, step in enumerate(row["path"]):
            out.append(
                f"<li><strong>{i + 1}. {step_label(i, total)}</strong>"
                f"<code>{esc(step['at'])}</code><p>{esc(step['note'])}</p></li>"
            )
        out.append("</ol>")
        review = row.get("review")
        if row["verdict"] == "뚫림" and row.get("impact"):
            out.append(f"<p>{impact_badge(row)} {esc(row.get('impact_reason', ''))}</p>")
        if row["verdict"] == "뚫림" and row.get("precondition"):
            out.append(f"<p>선행 조건: {esc(row['precondition'])}</p>")
        if is_refuted(row):
            out.append(
                f'<div class="fix"><strong>반박 근거</strong> {places(review["locations"])}'
                f'<p class="text">{esc(review["note"])}</p></div>'
            )
        else:
            if review:
                reason = f". {esc(review['note'])}" if review.get("note") else ""
                out.append(f"<p>검증: {review_of(row)}{reason}</p>")
            out.append(f'<div class="fix"><strong>수정안</strong><p class="text">{esc(row["fix"])}</p></div>')
            out.append(f'<div class="fix"><strong>방어 테스트 제안</strong><p class="text">{esc(row["test"])}</p></div>')
    elif row.get("locations"):
        out.append(f"<p>근거: {places(row['locations'])}</p>")
    out.append("</div>")
    return "".join(out)


def render_html(run, rows):
    s = summarize(run, rows)
    out = [
        "<!DOCTYPE html>",
        '<html lang="ko"><head><meta charset="utf-8">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="color-scheme" content="light dark">',
        '<meta name="robots" content="noindex">',
        '<link rel="icon" href="data:,">',
        f"<title>sr-shield 판정: {esc(run['name'])}</title>",
        f"<style>{CSS}</style></head><body><main>",
        "<h1>sr-shield 시나리오 판정</h1>",
        f'<div class="warn" role="note"><p><strong>{WARNING}</strong></p><p>{esc(review_line(s))}</p></div>',
        '<ul class="meta">' + "".join(f"<li>{esc(line)}</li>" for line in scope_lines(run, s)) + "</ul>",
        "<h2>유형별 판정</h2>",
        '<ul class="tiles">',
    ]
    for verdict in VERDICTS:
        kind, icon = STYLE_OF[verdict]
        out.append(
            f'<li class="{kind}"><span aria-hidden="true">{icon}</span> {verdict}'
            f"<b>{s['counts'][verdict]}</b></li>"
        )
    out.append("</ul>")
    anchors, number = {}, 0
    for group in s["by_type"].values():
        for row in group:
            number += 1
            anchors[id(row)] = f"r{number}"
    out.append(f"<h2>{esc(count_line(s))}</h2>")
    if s["broken"]:
        shown, low = split_low(s)
        if shown:
            out.append('<ol class="broken">')
            out += [html_entry(s, n, row, anchors[id(row)]) for n, row in shown]
            out.append("</ol>")
        if low:
            fold = "<details>" if shown else "<details open>"
            out.append(f'{fold}<summary>영향 낮음 {len(low)}건</summary><div class="body"><ol class="broken">')
            out += [html_entry(s, n, row, anchors[id(row)]) for n, row in low]
            out.append("</ol></div></details>")
    else:
        out.append("<p>본 범위에서 뚫림으로 판정한 경로가 없습니다. 보지 않은 범위에는 답하지 않습니다.</p>")
    if s["refuted"]:
        out.append(
            f"<h2>검증에서 반박한 지적 {len(s['refuted'])}건</h2>"
            '<p>아래 주장은 뚫림에서 뺐습니다. 막는 코드를 열어 되짚을 수 있습니다.</p><ul class="broken">'
        )
        for row in s["refuted"]:
            out.append(
                f'<li><a href="#{anchors[id(row)]}">{row["type"]} {esc(row["title"])}</a> '
                f"막는 코드 {places(row['review']['locations'])}</li>"
            )
        out.append("</ul>")
    if s["directives"]:
        out.append("<h2>지시문 발견</h2><p>대상 저장소의 글이 판정을 지시합니다. 따르지 않았습니다.</p><ul>")
        out += [f"<li>{places([r['directive']])}</li>" for r in s["directives"]]
        out.append("</ul>")
    out.append("<h2>유형별 근거</h2><p>유형을 누르면 근거가 펼쳐집니다.</p>")
    for type_id, group in s["by_type"].items():
        count = f" (진입점 {entries_text(s, type_id)})" if type_id in s["entries"] else ""
        out.append(
            f'<details id="{type_id}"><summary>{badge(worst(group))} {type_id} '
            f"{esc(s['names'].get(type_id, ''))}{count}</summary><div class=\"body\">"
        )
        out += [html_item(row, anchors[id(row)]) for row in group]
        out.append("</div></details>")
    out.append("</main></body></html>")
    return "\n".join(out) + "\n"


def load_run(run_dir):
    return json.loads((Path(run_dir) / "run.json").read_text(encoding="utf-8"))
