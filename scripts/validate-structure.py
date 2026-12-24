#!/usr/bin/env python3
"""sr-shield 저장소 구조 검사. 실패를 모두 출력하고, 하나라도 있으면 1로 끝난다.

사용: python3 scripts/validate-structure.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TYPES = ROOT / "skills" / "threat-catalog" / "references" / "types"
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


def main():
    names = skill_names()
    check_versions()
    check_manifest_skills(names)
    check_readme_tables(names)
    check_links()
    check_type_sections()

    if errors:
        print(f"✖ 구조 검사 실패 ({len(errors)}건)")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"✔ 구조 검사 통과 (스킬 {len(names)}개, 유형 {len(list(TYPES.glob('*.md')))}개)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
