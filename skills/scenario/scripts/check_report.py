#!/usr/bin/env python3
"""판정 결과 폴더를 검사한다.

사용: python3 check_report.py <결과 폴더>
종료 코드: 0 통과, 1 실패, 2 읽을 수 없음

검사하는 것: 판정 값과 필수 키, 근거 파일:줄의 존재, 비밀값 형식, 리포트와 원본의 일치.
"""
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import report

LOCATION = re.compile(r"(.+):([1-9]\d*)")
OUTPUTS = ("run.json", "verdicts.jsonl", "report.md", "report.html")
SECRET_FORMATS = (
    ("개인 키", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY")),
    ("클라우드 접근 키", re.compile(r"(?<![A-Za-z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}(?![0-9A-Z])")),
    ("저장소 토큰", re.compile(r"(?<![A-Za-z0-9])(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("메신저 토큰", re.compile(r"(?<![A-Za-z0-9])xox[abprs]-[A-Za-z0-9-]{10,}")),
    ("API 키", re.compile(r"(?<![A-Za-z0-9])(?:AIza[0-9A-Za-z_-]{35}|sk-[A-Za-z0-9_-]{20,}|(?:sk|rk)_live_[A-Za-z0-9]{16,})")),
    ("서명 토큰", re.compile(r"(?<![A-Za-z0-9])eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
    ("주소 속 비밀번호", re.compile(r"://[^/\s:@\"'<>]+:[^/\s:@\"'<>]{3,}@")),
    (
        "비밀값 대입",
        re.compile(
            r"(?i)(?:password|passwd|secret|api_?key|access_?key|private_?key|token)\w*\s*[:=]\s*"
            r"(?:\\?[\"']|&quot;|&#x27;)[^\"'\\&\s]{6,}(?:\\?[\"']|&quot;|&#x27;)"
        ),
    ),
)
SECRET_NAME = re.compile(r"(?i)passw(?:or)?d|pwd|secret|api_?key|private_?key|signing|credential|token|key|pepper|salt")
LITERAL = re.compile(r"\"([^\"\s]{8,})\"|'([^'\s]{8,})'|`([^`\s]{8,})`")
NOT_SECRET = re.compile(
    r"[A-Za-z]+|[A-Z0-9_]+|[a-z]+(?:_[a-z]+)+|[Xx]-[A-Za-z-]+|/.*|[a-z]+/[a-z0-9.+-]+"
    r"|(?i:.*(?:sha-?\d|md5|hmac|aes|rsa|pbkdf|utf-?8).*)"
)


def read_rows(run_dir):
    rows, errors = [], []
    text = (Path(run_dir) / "verdicts.jsonl").read_text(encoding="utf-8")
    for number, line in enumerate(text.split("\n"), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            errors.append(f"verdicts.jsonl:{number}: JSON이 아닙니다")
            continue
        if not isinstance(row, dict):
            errors.append(f"verdicts.jsonl:{number}: JSON 객체가 아닙니다")
            continue
        rows.append((number, row))
    return rows, errors


def source_lines(path):
    lines = path.read_bytes().split(b"\n")
    return lines[:-1] if lines and lines[-1] == b"" else lines


def check_location(root, value):
    """(오류, 파일 경로)를 돌려준다."""
    match = LOCATION.fullmatch(value) if isinstance(value, str) else None
    if not match:
        return f"위치는 '파일:줄' 형식이어야 합니다: {value!r}", None
    name, number = match[1], int(match[2])
    parts = Path(name).parts
    if Path(name).is_absolute() or ".." in parts or ".sr-shield" in parts:
        return f"위치는 저장소 기준 상대 경로여야 합니다: {value!r}", None
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        return f"저장소에 없는 파일입니다: {name!r}", None
    if number > len(source_lines(path)):
        return f"파일에 없는 줄입니다: {value!r}", None
    return None, path


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def check_data(run, rows):
    errors, cited = [], set()
    root = Path(run["root"]).resolve()
    names = report.type_names()
    seen = set()

    def locate(where, value):
        error, path = check_location(root, value)
        if error:
            errors.append(f"{where}: {error}")
        else:
            cited.add(path)

    for number, row in rows:
        where = f"verdicts.jsonl:{number}"
        if "directive" in row:
            locate(where, row["directive"])
            continue
        type_id, verdict = row.get("type"), row.get("verdict")
        if type_id not in names:
            errors.append(f"{where}: type은 유형 색인의 ID여야 합니다: {type_id!r}")
            continue
        if type_id not in run["types"]:
            errors.append(f"{where}: {type_id}은 이번 범위 밖의 유형입니다")
        if verdict not in report.VERDICTS:
            errors.append(f"{where}: verdict는 {', '.join(report.VERDICTS)} 중 하나여야 합니다")
            continue
        seen.add(type_id)
        locations = row.get("locations", [])
        if not isinstance(locations, list):
            errors.append(f"{where}: locations는 배열이어야 합니다")
            continue
        if verdict in ("뚫림", "막힘") and not locations:
            errors.append(f"{where}: {verdict}에는 locations가 필요합니다")
        for value in locations:
            locate(where, value)
        if verdict != "뚫림":
            if not filled(row.get("note")):
                errors.append(f"{where}: {verdict}에는 note가 필요합니다")
            continue
        for key in ("title", "fix", "test"):
            if not filled(row.get(key)):
                errors.append(f"{where}: 뚫림에는 {key}가 필요합니다")
        steps = row.get("path")
        if not isinstance(steps, list) or not steps:
            errors.append(f"{where}: 뚫림에는 path 배열이 필요합니다")
            continue
        for step in steps:
            if not isinstance(step, dict) or not filled(step.get("note")):
                errors.append(f"{where}: path의 항목에는 at과 note가 필요합니다")
            elif step.get("at") not in locations:
                errors.append(f"{where}: path의 at은 locations에 있어야 합니다: {step.get('at')!r}")
    for type_id in run["types"]:
        if type_id not in seen:
            errors.append(f"판정이 없는 유형이 있습니다: {type_id}")
    return errors, cited


def check_secrets(run_dir, cited):
    """값은 출력하지 않는다."""
    errors = []
    literals = {}
    root_files = sorted(cited)
    for path in root_files:
        for number, line in enumerate(source_lines(path), 1):
            text = line.decode("utf-8", errors="replace")
            if not SECRET_NAME.search(text):
                continue
            for groups in LITERAL.findall(text):
                value = "".join(groups)
                if not NOT_SECRET.fullmatch(value):
                    literals.setdefault(value, f"{path.name}:{number}")
    for name in OUTPUTS:
        path = Path(run_dir) / name
        if not path.is_file():
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
            for kind, pattern in SECRET_FORMATS:
                if pattern.search(line):
                    errors.append(f"{name}:{number}: 비밀값 형식이 있습니다 ({kind})")
            for value, origin in literals.items():
                if value in line:
                    errors.append(f"{name}:{number}: 대상 코드 {origin}의 비밀값으로 보이는 글이 있습니다")
    return errors


def check(run_dir, rendered=True):
    run_dir = Path(run_dir)
    run = report.load_run(run_dir)
    rows, errors = read_rows(run_dir)
    data_errors, cited = check_data(run, rows)
    errors += data_errors
    errors += check_secrets(run_dir, cited)
    if rendered and not errors:
        plain = [row for _, row in rows]
        for name, render in (("report.md", report.render_md), ("report.html", report.render_html)):
            path = run_dir / name
            if not path.is_file():
                errors.append(f"{name}이 없습니다")
            elif path.read_bytes() != render(run, plain).encode("utf-8"):
                errors.append(f"{name}이 verdicts.jsonl에서 만든 것과 다릅니다")
    return errors


def main(argv):
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        errors = check(argv[0])
    except (OSError, ValueError, KeyError) as e:
        print(f"읽을 수 없습니다: {e}", file=sys.stderr)
        return 2
    for error in errors:
        print(f"  - {error}")
    print(f"✖ 검사 실패 ({len(errors)}건)" if errors else "✔ 검사 통과")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
