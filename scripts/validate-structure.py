#!/usr/bin/env python3
"""sr-shield 저장소 구조 검사. 실패를 모두 출력하고, 하나라도 있으면 1로 끝난다.

사용: python3 scripts/validate-structure.py
"""
import json
import re
import sys
from pathlib import Path

import build_page

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "skills" / "threat-catalog"
TYPES = CATALOG / "references" / "types"
STANDARDS_MAP = CATALOG / "references" / "standards-map.md"
COVERAGE = CATALOG / "references" / "coverage.md"
SOURCES = ROOT / "docs" / "sources.md"
STANDARD_ID = re.compile(
    r"(?<![A-Za-z0-9])(?:API\d+:\d{4}|A\d{2}:\d{4}|CWE-\d+|v\d+\.\d+\.\d+-\d+\.\d+\.\d+)"
)
SHORTHAND_ID = re.compile(r"v\d+\.\d+\.\d+-\d+\.\d+\.\d+,\s*\d+\.\d+")
TYPE_ROW = re.compile(r"^\|\s*(T\d{2})\s*\|(.*)$", re.M)
BANNED_NAMES = (
    "Java", "Kotlin", "Python", "JavaScript", "TypeScript", "Ruby", "PHP", "Golang",
    "Rust", "Scala", "Swift", "C#", "Node.js", "Spring", "Django", "Flask", "FastAPI",
    "Express", "NestJS", "Next.js", "Rails", "Laravel", "ASP.NET", "React", "Vue",
    "Angular", "jQuery", "Hibernate", "JPA", "MyBatis", "Sequelize", "Prisma", "Mongoose",
)
BANNED_APIS = (
    "innerHTML", "textContent", "createTextNode", "dangerouslySetInnerHTML", "v-html",
    "child_process", "subprocess", "os.system", "Runtime.exec", "ProcessBuilder",
    "pickle", "MessageDigest", "$where",
)
BANNED_SHAPES = (
    r"(?<![A-Za-z0-9])@[A-Za-z]\w+",
    r"[A-Za-z_]\w*\(\)",
    r"[A-Za-z_]\w*\.[A-Za-z_]\w*\(",
    r"(?<![A-Za-z0-9])[a-z]+(?:\.[a-z][a-z-]*){2,}",
)
TOP10_ITEMS = tuple(f"A{n:02}:2025" for n in range(1, 11)) + tuple(f"API{n}:2023" for n in range(1, 11))
REQUIRED_SECTIONS = (
    "공격 요지",
    "적용 신호",
    "진입점",
    "피해 지점",
    "추적 질문",
    "막힘으로 인정하는 근거",
    "흔한 오판",
    "방어 요건",
    "방어 테스트 형태",
)

errors = []


def load_json(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def skill_names():
    return sorted(p.name for p in (ROOT / "skills").iterdir() if p.is_dir())


def check_versions():
    market = load_json(".claude-plugin/marketplace.json")
    entry = (market.get("plugins") or [{}])[0]
    versions = {
        "plugin.json version": load_json(".claude-plugin/plugin.json").get("version"),
        "marketplace.json metadata.version": market.get("metadata", {}).get("version"),
        "marketplace.json plugins[0].version": entry.get("version"),
    }
    if None in versions.values() or len(set(versions.values())) != 1:
        lines = "\n".join(f"    {v}  {k}" for k, v in versions.items())
        errors.append(f"버전 3곳이 다르거나 없습니다:\n{lines}")


def check_manifest_skills(names):
    listed = set(load_json(".claude-plugin/plugin.json").get("skills", []))
    expected = {f"./skills/{n}" for n in names}
    for s in sorted(expected - listed):
        errors.append(f"plugin.json skills 배열에 없음: {s}")
    for s in sorted(listed - expected):
        errors.append(f"plugin.json skills 배열에만 있음(폴더 없음): {s}")
    for n in names:
        if not (ROOT / "skills" / n / "SKILL.md").is_file():
            errors.append(f"SKILL.md 없음: skills/{n}/")


def check_agents():
    files = sorted((ROOT / "agents").glob("*.md"))
    for name in ("path-tracer", "verdict-verifier"):
        if ROOT / "agents" / f"{name}.md" not in files:
            errors.append(f"에이전트 파일 없음: agents/{name}.md")
    for path in files:
        head = path.read_text(encoding="utf-8").split("---")[1]
        fields = dict(line.split(":", 1) for line in head.splitlines() if ":" in line)
        if fields.get("name", "").strip() != path.stem:
            errors.append(f"에이전트의 name이 파일 이름과 다름: {path.name}")
        if fields.get("tools", "").strip() != "Read, Grep, Glob":
            errors.append(f"에이전트의 tools는 'Read, Grep, Glob'이어야 합니다: {path.name}")
        for key in ("hooks", "permissionMode", "mcpServers"):
            if key in fields:
                errors.append(f"플러그인 에이전트에서 무시되는 필드: {path.name} → {key}")


def check_readme_tables(names):
    row = re.compile(r"^\|\s*`([a-z0-9-]+)`", re.M)
    for readme in ("README.md", "README.ko.md"):
        rows = set(row.findall((ROOT / readme).read_text(encoding="utf-8")))
        for n in names:
            if n not in rows:
                errors.append(f"{readme} 스킬 표에 없음: {n}")
        for n in sorted(rows - set(names)):
            errors.append(f"{readme} 스킬 표에만 있음(폴더 없음): {n}")


def check_links():
    link = re.compile(r"\]\(([^)\s]+)\)")
    for md in sorted(ROOT.rglob("*.md")):
        if ".git" in md.relative_to(ROOT).parts:
            continue
        for target in link.findall(md.read_text(encoding="utf-8")):
            if target.startswith("#") or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
                continue
            if not (md.parent / target.split("#", 1)[0]).exists():
                errors.append(f"링크 대상 없음: {md.relative_to(ROOT)} → {target}")


def check_type_sections():
    files = sorted(TYPES.glob("*.md"))
    if not files:
        errors.append(f"유형 파일이 없습니다: {TYPES.relative_to(ROOT)}")
    for path in files:
        parts = re.split(r"^## +(.+?)[ \t]*$", path.read_text(encoding="utf-8"), flags=re.M)
        sections = dict(zip(parts[1::2], parts[2::2]))
        for name in REQUIRED_SECTIONS:
            if not sections.get(name, "").strip():
                errors.append(f"필수 절이 없거나 비어 있음: {path.relative_to(ROOT)} → {name}")


def type_files():
    return {p.name[:3]: p for p in sorted(TYPES.glob("*.md"))}


def source_ids():
    ids = set()
    for line in SOURCES.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 7 or not STANDARD_ID.fullmatch(cells[1]):
            continue
        if not cells[4].startswith("https://") or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", cells[5]):
            errors.append(f"docs/sources.md에 주소나 확인일이 없음: {cells[1]}")
        ids.add(cells[1])
    return ids


def map_rows():
    if not STANDARDS_MAP.is_file():
        errors.append(f"대응 표가 없습니다: {STANDARDS_MAP.relative_to(ROOT)}")
        return {}
    rows = {}
    for type_id, rest in TYPE_ROW.findall(STANDARDS_MAP.read_text(encoding="utf-8")):
        if type_id in rows:
            errors.append(f"대응 표에 유형이 두 번 있음: {type_id}")
        rows[type_id] = set(STANDARD_ID.findall(rest))
    return rows


def check_standard_ids():
    known = source_ids()
    rows = map_rows()
    files = type_files()
    texts = {p: p.read_text(encoding="utf-8") for p in files.values()}
    if STANDARDS_MAP.is_file():
        texts[STANDARDS_MAP] = STANDARDS_MAP.read_text(encoding="utf-8")
    for path, text in texts.items():
        rel = path.relative_to(ROOT)
        for found in SHORTHAND_ID.findall(text):
            errors.append(f"표준 ID를 줄여 쓰지 않습니다: {rel} → {found}")
        for i in sorted(set(STANDARD_ID.findall(text)) - known):
            errors.append(f"docs/sources.md에 없는 표준 ID: {rel} → {i}")
    for type_id in sorted(set(files) | set(rows)):
        if type_id not in rows:
            errors.append(f"대응 표에 없는 유형: {type_id}")
        elif type_id not in files:
            errors.append(f"대응 표에만 있는 유형(파일 없음): {type_id}")
        else:
            in_file = set(STANDARD_ID.findall(texts[files[type_id]]))
            for i in sorted(in_file - rows[type_id]):
                errors.append(f"유형 파일에만 있는 표준 ID: {type_id} → {i}")
            for i in sorted(rows[type_id] - in_file):
                errors.append(f"대응 표에만 있는 표준 ID: {type_id} → {i}")


def check_coverage():
    if not COVERAGE.is_file():
        errors.append(f"표준 항목별 표가 없습니다: {COVERAGE.relative_to(ROOT)}")
        return
    names = {}
    for line in SOURCES.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 3 and cells[1] in TOP10_ITEMS:
            names[cells[1]] = cells[2]
    mapped = {}
    for type_id, ids in map_rows().items():
        for i in ids:
            mapped.setdefault(i, set()).add(type_id)
    seen = []
    for line in COVERAGE.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.split("|")[1:-1]]
        if len(cells) != 4 or not STANDARD_ID.fullmatch(cells[0]):
            continue
        item, name, covered, gap = cells
        seen.append(item)
        listed = set() if covered == "-" else {t.strip() for t in covered.split(",")}
        if listed != mapped.get(item, set()):
            errors.append(f"coverage.md의 유형이 대응 표와 다름: {item} → 대응 표는 {', '.join(sorted(mapped.get(item, []))) or '-'}")
        if name != names.get(item):
            errors.append(f"coverage.md의 항목 이름이 docs/sources.md와 다름: {item}")
        if not gap or gap == "-":
            errors.append(f"coverage.md에 다루지 않는 범위가 없음: {item}")
    if sorted(seen) != sorted(TOP10_ITEMS):
        errors.append(f"coverage.md는 표준 항목 20개를 한 번씩 적어야 합니다: {sorted(set(seen) ^ set(TOP10_ITEMS))}")


def check_type_index():
    index = {}
    for type_id, rest in TYPE_ROW.findall((CATALOG / "SKILL.md").read_text(encoding="utf-8")):
        if type_id in index:
            errors.append(f"색인에 유형이 두 번 있음: {type_id}")
        link = re.search(r"\]\(references/types/([^)]+)\)", rest)
        index[type_id] = link.group(1) if link else None
    files = type_files()
    if len(files) != len(list(TYPES.glob("*.md"))):
        errors.append("같은 ID를 쓰는 유형 파일이 둘 이상 있습니다")
    for type_id in sorted(set(files) | set(index)):
        if type_id not in index:
            errors.append(f"색인에 없는 유형: {type_id}")
        elif type_id not in files:
            errors.append(f"색인에만 있는 유형(파일 없음): {type_id}")
        elif index[type_id] != files[type_id].name:
            errors.append(f"색인의 링크가 유형 파일과 다름: {type_id} → {index[type_id]}")


def check_type_neutrality():
    words = "|".join(re.escape(w) for w in BANNED_NAMES + BANNED_APIS)
    patterns = [re.compile(rf"(?<![A-Za-z0-9])(?:{words})(?![A-Za-z0-9])", re.I)]
    patterns += [re.compile(p) for p in BANNED_SHAPES]
    for path in type_files().values():
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            prose = re.sub(r"\]\(https://[^)]+\)", "]", line)
            for pattern in patterns:
                for found in pattern.findall(prose):
                    errors.append(
                        f"특정 언어나 프레임워크의 이름과 API: {path.relative_to(ROOT)}:{number} → {found}"
                    )


def check_page():
    if not build_page.PAGE.is_file():
        errors.append("소개 페이지가 없습니다: docs/index.html")
        return
    try:
        errors.extend(build_page.check(build_page.PAGE.read_text(encoding="utf-8")))
    except (ValueError, KeyError, AttributeError) as e:
        errors.append(f"소개 페이지의 생성 구역을 만들 수 없습니다: {e}")


def main():
    names = skill_names()
    check_versions()
    check_manifest_skills(names)
    check_agents()
    check_readme_tables(names)
    check_links()
    check_type_sections()
    check_standard_ids()
    check_coverage()
    check_type_index()
    check_type_neutrality()
    check_page()

    if errors:
        print(f"✖ 구조 검사 실패 ({len(errors)}건)")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"✔ 구조 검사 통과 (스킬 {len(names)}개, 유형 {len(list(TYPES.glob('*.md')))}개)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
