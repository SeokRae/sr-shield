#!/usr/bin/env python3
"""docs/index.html의 생성 구역을 유형 문서, 판정 표, 표준 항목별 표, plugin.json 버전으로 채운다.

사용: python3 scripts/build_page.py
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "index.html"
CATALOG = ROOT / "skills" / "threat-catalog"
TYPES = CATALOG / "references" / "types"

GROUPS = (
    ("권한", "로그인한 사람이 해도 되는 일인가", ("T01", "T02", "T03")),
    ("인증", "요청한 사람이 정말 그 사람인가", ("T04", "T05")),
    ("입력", "밖에서 온 값과 요청이 명령, 화면, 주소, 경로, 동작이 되는가", ("T06", "T07", "T08", "T09", "T10", "T11", "T15", "T20")),
    ("비밀과 설정", "비밀값, 설정, 가져온 코드, 남은 처리부를 안전하게 다루는가", ("T12", "T13", "T14", "T19")),
    ("운영", "많이, 동시에, 실패할 때도 규칙이 지켜지고 흔적이 남는가", ("T16", "T17", "T18", "T21")),
)
MARK = re.compile(r"(<!-- gen:([a-z]+) -->)(.*?)(<!-- /gen:\2 -->)", re.S)
LINK = re.compile(r"\[([^\]]+)\]\((https://[^)\s]+)\)")


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)


def table_rows(text, first_cell):
    for line in text.splitlines():
        cells = [c.strip() for c in line.split("|")[1:-1]]
        if cells and re.fullmatch(first_cell, cells[0]):
            yield cells


def read_type(path):
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"^## +(.+?)[ \t]*$", text, flags=re.M)
    head, sections = parts[0], dict(zip(parts[1::2], parts[2::2]))
    title = re.search(r"^# (T\d{2}) (.+)$", head, re.M)
    line = re.search(r"^표준: (.+)$", head, re.M)
    standards = []
    pieces = LINK.split(line.group(1))
    for label, url, after in zip(pieces[1::3], pieces[2::3], pieces[3::3]):
        name = after.split(",")[0].strip()
        if name == "ASVS":
            name = ""
        if label.startswith("v"):
            label = f"ASVS {label}"
        standards.append((label, url, name))
    requirements = [l[2:].strip() for l in sections["방어 요건"].splitlines() if l.startswith("- ")]
    others = [l for l in sections["방어 요건"].splitlines() if l.strip() and not l.startswith("- ")]
    if others or not requirements or not standards:
        raise ValueError(f"{path.name}: 방어 요건이나 표준 줄의 모양이 생성 스크립트와 맞지 않습니다")
    summary = [" ".join(p.split()) for p in sections["공격 요지"].strip().split("\n\n")]
    return {
        "id": title.group(1),
        "name": title.group(2).strip(),
        "summary": summary,
        "requirements": requirements,
        "standards": standards,
    }


def render_types():
    types = {t["id"]: t for t in map(read_type, sorted(TYPES.glob("*.md")))}
    index = (CATALOG / "SKILL.md").read_text(encoding="utf-8")
    signals = {c[0]: c[2] for c in table_rows(index, r"T\d{2}")}
    grouped = [i for _, _, ids in GROUPS for i in ids]
    if sorted(grouped) != sorted(types):
        raise ValueError(f"build_page.py의 GROUPS와 유형 파일이 다릅니다: {sorted(set(grouped) ^ set(types))}")
    out = ['<div class="controls filter" role="group" aria-label="묶음 고르기">']
    out.append(f'<button type="button" data-filter="" aria-pressed="true">전체 <span>{len(types)}</span></button>')
    out += [
        f'<button type="button" data-filter="{group}" aria-pressed="false">{group} <span>{len(ids)}</span></button>'
        for group, _, ids in GROUPS
    ]
    out.append("</div>")
    for number, (group, question, ids) in enumerate(GROUPS, 1):
        out.append(f'<section class="group" data-group="{group}" aria-labelledby="g-{number}">')
        out.append(f'<h3 id="g-{number}">{group} <span>{question}</span></h3>')
        out.append('<div class="cards">')
        for type_id in ids:
            t = types[type_id]
            out.append(f'<details class="type" id="{type_id}">')
            out.append(
                f'<summary><span class="tid">{type_id}</span><span class="tname">{inline(t["name"])}</span>'
                f'<span class="tsig">{inline(signals[type_id])}</span></summary>'
            )
            out.append('<div class="tbody">')
            out.append("<h4>공격 요지</h4>")
            out += [f"<p>{inline(p)}</p>" for p in t["summary"]]
            out.append("<h4>방어 요건</h4><ul>")
            out += [f"<li>{inline(r)}</li>" for r in t["requirements"]]
            out.append('</ul><h4>표준</h4><ul class="std">')
            for label, url, name in t["standards"]:
                tail = f" {inline(name)}" if name else ""
                out.append(f'<li><a href="{html.escape(url)}">{inline(label)}</a>{tail}</li>')
            out.append("</ul></div></details>")
        out.append("</div></section>")
    return "\n".join(out)


def render_verdicts():
    text = (CATALOG / "SKILL.md").read_text(encoding="utf-8")
    names = {"뚫림": ("bad", "✖"), "막힘": ("good", "✔"), "확인하지 못함": ("unknown", "?"), "해당 없음": ("none", "∅")}
    rows = list(table_rows(text, "|".join(names)))
    if len(rows) != len(names):
        raise ValueError("threat-catalog/SKILL.md의 판정 표가 네 줄이 아닙니다")
    out = ['<dl class="verdicts">']
    for name, condition, basis in rows:
        kind, icon = names[name]
        out.append(f'<div><dt class="v {kind}"><span aria-hidden="true">{icon}</span> {name}</dt>')
        out.append(f"<dd>{inline(condition)}<small>근거로 적는 것: {inline(basis)}</small></dd></div>")
    out.append("</dl>")
    return "\n".join(out)


def render_coverage():
    text = (CATALOG / "references" / "coverage.md").read_text(encoding="utf-8")
    rows = list(table_rows(text, r"A(?:PI)?\d+:\d{4}"))
    if not rows:
        raise ValueError("coverage.md에 표준 항목이 없습니다")
    out = []
    for title, is_api in (("OWASP Top 10 2025", False), ("API Security Top 10 2023", True)):
        out.append(f"<h3>{title}</h3>")
        out.append('<ul class="rows">')
        for item, name, covered, gap in (r for r in rows if r[0].startswith("API") == is_api):
            links = " ".join(f'<a href="#{t}">{t}</a>' for t in covered.split(", ") if t != "-") or "없음"
            out.append(
                f"<li><strong>{item}</strong> {inline(name)}<br>다루는 유형: {links}"
                f'<br><span class="note">다루지 않는 범위: {inline(gap)}</span></li>'
            )
        out.append("</ul>")
    return "\n".join(out)


def plugin_version():
    return json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


def regions():
    return {
        "version": f"v{plugin_version()}",
        "count": str(len(list(TYPES.glob("*.md")))),
        "types": "\n" + render_types() + "\n",
        "verdicts": "\n" + render_verdicts() + "\n",
        "coverage": "\n" + render_coverage() + "\n",
    }


def check(page):
    """페이지가 원본과 어긋난 점을 문장 목록으로 돌려준다."""
    content = regions()
    found = {}
    for match in MARK.finditer(page):
        found.setdefault(match.group(2), []).append(match.group(3))
    errors = []
    labels = {"version": "버전이", "count": "유형 수가", "types": "유형 카드가", "verdicts": "판정 설명이", "coverage": "표준 항목별 표가"}
    for name, expected in content.items():
        if name not in found:
            errors.append(f"docs/index.html에 생성 구역이 없습니다: gen:{name}")
        elif any(actual != expected for actual in found[name]):
            errors.append(f"docs/index.html의 {labels[name]} 원본과 다릅니다. python3 scripts/build_page.py를 실행합니다")
    for name in sorted(set(found) - set(content)):
        errors.append(f"docs/index.html에 모르는 생성 구역이 있습니다: gen:{name}")
    for version in sorted(set(re.findall(r"(?<![\w./])v(\d+\.\d+\.\d+)(?![\d./-])", page))):
        if version != plugin_version():
            errors.append(f"docs/index.html의 버전 v{version}이 plugin.json의 v{plugin_version()}과 다릅니다")
    return errors


def main():
    content = regions()
    page = PAGE.read_text(encoding="utf-8")
    PAGE.write_text(
        MARK.sub(lambda m: m.group(1) + content.get(m.group(2), m.group(3)) + m.group(4), page),
        encoding="utf-8",
    )
    errors = check(PAGE.read_text(encoding="utf-8"))
    for e in errors:
        print(f"✖ {e}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
