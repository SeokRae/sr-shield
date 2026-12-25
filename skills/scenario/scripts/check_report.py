#!/usr/bin/env python3
"""판정 결과 폴더를 검사한다.

사용: python3 check_report.py <결과 폴더>
종료 코드: 0 통과, 1 실패, 2 읽을 수 없음

검사하는 것: 판정 값과 필수 키, 근거 파일:줄의 존재, 그 줄에 근거 글이 있는지, 비밀값, 리포트와 원본의 일치.
"""
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import report

LOCATION = re.compile(r"(.+):([1-9]\d*)")
MIN_LETTERS = 3
MIN_QUOTE = 8
MIN_WHOLE_LINE = 5
SECRET_OVERLAP = 4
MIN_SECRET_LITERAL = 8
OUTPUTS = ("run.json", "verdicts.jsonl", "report.md", "report.html")
PRIVATE_KEY = "개인 키"
SECRET_FORMATS = (
    (PRIVATE_KEY, re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY")),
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
            r"(?:\\?[\"']|&quot;|&#x27;)(?P<value>[^\"'\\&\s]{6,})(?:\\?[\"']|&quot;|&#x27;)"
        ),
    ),
)
SECRET_NAME = re.compile(r"(?i)passw(?:or)?d|passphrase|pwd|secret|api_?key|private_?key|signing|credential|token|key|pepper|salt")
LITERAL = re.compile(r"\"([^\"\s]{8,})\"|'([^'\s]{8,})'|`([^`\s]{8,})`")
NOT_SECRET = re.compile(
    r"[A-Za-z]+|[A-Z0-9_]+|[a-z]+(?:_[a-z]+)+|[Xx]-[A-Za-z-]+|/.*|[a-z]+/[a-z0-9.+-]+"
    r"|(?i:.*(?:sha-?\d|md5|hmac|aes|rsa|pbkdf|utf-?8).*)"
)
INTERPOLATION = re.compile(r"\$\{[^{}]*\}|\{[A-Za-z_][A-Za-z0-9_.]*(?:![rsa])?(?::[^{}]*)?\}")


SECRET_ENDING = re.compile(
    r"(?i)(?:passw(?:or)?d|passwd|passphrase|pwd|secret|secret_?key|api_?key|access_?key|private_?key|signing_?key"
    r"|credentials?|token|pepper|salt|(?<=[_.-])(?:key|pass))(?:[_.-]?(?:value|base|base64|prod|dev|test|stage|staging|local|\d+))*$"
)
NAME = r"(?P<name>[A-Za-z_][\w.-]*)"
SPACED_ASSIGNMENT = re.compile(
    NAME + r"""["']?\s*(?::\s*[\w\[\]]+\s*(?==))?(?:===?|!==?|:=|=>|=|:)\s*"""
    r"""(?P<open>["'`])(?P<value>(?:(?!(?P=open)).)*\s(?:(?!(?P=open)).)*)(?P=open)"""
)
CONFIG_LINE = re.compile(r"""^\s*(?:-\s+)?(?:export\s+|set\s+)?["']?""" + NAME + r"""["']?\s*[:=]\s*(?P<value>\S.*)$""")
CONFIG_PAIR = re.compile(r"""(?<![\w.$])""" + NAME + r"""=(?P<value>"[^"]*"|'[^']*'|[^\s;&,"']+)""")
DOCKER_LINE = re.compile(r"^\s*(?:ENV|ARG)\s+" + NAME + r"\s+(?P<value>\S.*)$")
CONFIG_SUFFIXES = (".env", ".envrc", ".npmrc", ".yml", ".yaml", ".properties", ".ini", ".cfg", ".conf", ".toml")
SHELL_SUFFIXES = (".sh", ".bash", ".zsh")
PLACEHOLDER = re.compile(
    r"<[^<>]*>|\$[A-Za-z_]\w*|\$\([^()]*\)|\$\{[^{}]*\}|\$\{\{.*\}\}|\{\{.*\}\}|[*xX]{3,}|(?i:change[-_]?(?:me|it)|your[-_ ].*)"
)
NOT_LITERAL = re.compile(
    r"\$\d|\$\(.*|`.*|%\w+%|[{\[|>].*|![A-Za-z]+(?:\s.*)?|\*[A-Za-z_][\w-]*"
    r"|(?i:null|none|true|false|str|string)"
)
WORDS = re.compile(r"[A-Za-z]+(?:[_./-][A-Za-z]+)*|/.*")
MIN_CONFIG_VALUE = 6


def secret_like(value):
    """변수를 이어 붙인 글은, 고정된 부분이 짧으면 비밀값으로 보지 않는다."""
    if NOT_SECRET.fullmatch(value) or PLACEHOLDER.fullmatch(value):
        return False
    fixed = INTERPOLATION.sub("", value)
    return fixed == value or len(fixed) >= MIN_SECRET_LITERAL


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


def squeeze(text):
    return " ".join(text.split())


def weak_quote(quote, line):
    """줄을 가리키지 못하는 글이면 True."""
    size = len(quote.replace(" ", ""))
    if sum(c.isalnum() for c in quote) < MIN_LETTERS:
        return True
    return size < MIN_QUOTE and not (quote == line and size >= MIN_WHOLE_LINE)


def format_spans(pattern, line):
    """알려진 비밀값 형식의 위치. 자리 표시 값을 대입한 것은 뺀다."""
    for match in pattern.finditer(line):
        if "value" not in pattern.groupindex:
            yield match.span()
        elif not PLACEHOLDER.fullmatch(match["value"]):
            yield match.span("value")


def message_like(value):
    """숫자 없이 그 이름을 말하거나 한글 같은 글자가 있으면 화면 문구로 본다."""
    return not any(c.isdigit() for c in value) and (bool(SECRET_NAME.search(value)) or not value.isascii())


def literal_spans(line):
    if SECRET_NAME.search(line):
        for match in LITERAL.finditer(line):
            group = match.lastindex
            if secret_like(match[group]):
                yield match.span(group)
    for match in SPACED_ASSIGNMENT.finditer(line):
        value = match["value"]
        if value.startswith("$(") or message_like(value) or not SECRET_ENDING.search(match["name"]):
            continue
        if len(value.strip()) >= MIN_SECRET_LITERAL and secret_like(value):
            yield match.span("value")


def config_spans(filename, line):
    """따옴표 없이도 값이 글자 그대로인 설정 파일, 셸, Dockerfile에서 값의 위치를 찾는다."""
    lower = filename.lower()
    docker = lower.startswith(("dockerfile", "containerfile")) or lower.endswith(".dockerfile")
    config = lower.startswith(".env") or lower.endswith(CONFIG_SUFFIXES)
    if not (docker or config or lower.endswith(SHELL_SUFFIXES)):
        return
    matches = list(CONFIG_PAIR.finditer(line))
    if config:
        matches += filter(None, [CONFIG_LINE.match(line)])
    if docker:
        matches += filter(None, [DOCKER_LINE.match(line)])
    for match in matches:
        if not SECRET_ENDING.search(match["name"]):
            continue
        start, value = match.start("value"), match["value"].rstrip()
        if value[0] in "\"'" and value.find(value[0], 1) > 0:
            start, value = start + 1, value[1 : value.find(value[0], 1)]
        else:
            value = re.split(r"\s#", value)[0].rstrip()
        if len(value) >= MIN_CONFIG_VALUE and not (PLACEHOLDER.fullmatch(value) or NOT_LITERAL.fullmatch(value)):
            yield start, start + len(value)


def secret_spans(filename, line):
    yield from literal_spans(line)
    yield from config_spans(filename, line)
    for kind, pattern in SECRET_FORMATS:
        if kind == PRIVATE_KEY:
            continue
        yield from format_spans(pattern, line)


def names_secret(quote, line, spans):
    """근거 글이 비밀값 앞의 이름 전부이면 True. 짧아도 근거로 받는다."""
    if not spans or sum(c.isalnum() for c in quote) < MIN_LETTERS:
        return False
    ends = " \"'`:="
    return quote.rstrip(ends) == line[: min(start for start, _ in spans)].rstrip(ends)


def covers_secret(quote, line, spans):
    for start, end in spans:
        need = min(SECRET_OVERLAP, end - start)
        at = line.find(quote)
        while at >= 0:
            if min(end, at + len(quote)) - max(start, at) >= need:
                return True
            at = line.find(quote, at + 1)
    return False


def check_quote(path, value, quote):
    """오류를 돌려준다. 근거 글과 코드의 글은 오류에 싣지 않는다."""
    if not isinstance(quote, str) or not quote.strip():
        return f"{value}의 근거 글이 evidence에 없습니다"
    name, number = value.rsplit(":", 1)

    def unusable(text):
        return weak_quote(quote, text) and not names_secret(quote, text, list(secret_spans(path.name, text)))

    lines = [squeeze(line.decode("utf-8", errors="replace")) for line in source_lines(path)]
    line, quote = lines[int(number) - 1], squeeze(quote)
    if quote not in line:
        found = [str(n) for n, text in enumerate(lines, 1) if quote in text and not unusable(text)]
        if found:
            return f"{value}에 근거 글이 없습니다. 이 글이 있는 줄: {', '.join(found)}"
        return f"{value}에 근거 글이 없고, {name}의 다른 줄에도 쓸 수 있는 곳이 없습니다. 줄 번호가 보이게 다시 읽습니다"
    if unusable(line):
        return f"{value}의 근거 글이 너무 짧거나 기호뿐입니다. 그 줄의 코드를 {MIN_QUOTE}자 이상 옮깁니다"
    if covers_secret(quote, line, list(secret_spans(path.name, line))):
        return f"{value}의 근거 글이 비밀값으로 보이는 글에 걸칩니다. 값을 빼고 이름만 옮깁니다"
    return None


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def check_impact(run, rows):
    """뚫림 줄의 영향. impact를 쓰기 전에 만든 결과 폴더는 필드가 없어도 받는다."""
    errors = []
    for number, row in rows:
        if row.get("verdict") != "뚫림":
            continue
        where = f"verdicts.jsonl:{number}"
        impact = row.get("impact")
        if impact is None:
            if run.get("impact") or "impact_reason" in row:
                errors.append(f"{where}: 뚫림에는 impact가 필요합니다")
            continue
        if impact not in report.IMPACTS:
            errors.append(f"{where}: impact는 {', '.join(report.IMPACTS)} 중 하나여야 합니다")
        if not filled(row.get("impact_reason")):
            errors.append(f"{where}: impact에는 impact_reason이 필요합니다")
    return errors


def whole(value):
    return type(value) is int and value >= 0


def check_entries(run, rows):
    """유형마다 본 진입점 수와 전체 수. 이 줄을 쓰기 전에 만든 결과 폴더는 없어도 받는다."""
    errors, counts, verdicts = [], {}, {}
    for number, row in rows:
        where = f"verdicts.jsonl:{number}"
        if "directive" in row:
            continue
        type_id = row.get("type")
        if not report.is_entries(row):
            if row.get("verdict") in report.VERDICTS:
                verdicts.setdefault(type_id, []).append(row["verdict"])
            continue
        if type_id not in run["types"]:
            errors.append(f"{where}: {type_id!r}은 이번 범위의 유형이 아닙니다")
            continue
        if type_id in counts:
            errors.append(f"{where}: {type_id}의 진입점 수 줄은 하나여야 합니다")
        value = row["entries"]
        seen, total = (value.get("seen"), value.get("total")) if isinstance(value, dict) else (None, None)
        if not whole(seen) or not (total is None or whole(total) and seen <= total):
            errors.append(f"{where}: entries는 0 이상의 seen과 total이어야 하고 seen은 total 이하여야 합니다. 세지 못한 total은 null입니다")
        counts[type_id] = (seen, total)
        left = row.get("left", [])
        if not isinstance(left, list) or not all(filled(name) for name in left):
            errors.append(f'{where}: left는 "이름: 이유" 글의 배열이어야 합니다')
    if not run.get("entries"):
        return errors
    for type_id, group in verdicts.items():
        worst = min(group, key=report.VERDICTS.index)
        if type_id not in run["types"] or worst == "해당 없음":
            continue
        if type_id not in counts:
            errors.append(f'{type_id}: 진입점 수 줄이 없습니다. {{"type":"{type_id}","entries":{{"seen":본 수,"total":전체 수}}}}')
            continue
        seen, total = counts[type_id]
        if worst == "막힘" and (not total or seen != total):
            errors.append(f"{type_id}: 진입점을 모두 보지 않은 유형은 막힘이 아닙니다. 나머지를 보거나 확인하지 못함 줄을 더합니다")
        if worst == "뚫림" and seen == 0:
            errors.append(f"{type_id}: 뚫림이 있으면 seen은 1 이상이어야 합니다")
    return errors


def check_precondition(run, rows):
    errors = []
    for number, row in rows:
        if row.get("verdict") != "뚫림" or not (run.get("precondition") or "precondition" in row):
            continue
        if not filled(row.get("precondition")):
            errors.append(f'verdicts.jsonl:{number}: 뚫림에는 precondition이 필요합니다. 없으면 "{report.NO_CONDITION}"')
    return errors


def check_data(run, rows):
    errors, cited = [], set()
    root = Path(run["root"]).resolve()
    names = report.type_names()
    seen = set()

    def locate(where, value, evidence):
        error, path = check_location(root, value)
        if error:
            errors.append(f"{where}: {error}")
            return
        cited.add(path)
        error = check_quote(path, value, evidence.get(value))
        if error:
            errors.append(f"{where}: {error}")

    for number, row in rows:
        where = f"verdicts.jsonl:{number}"
        evidence = row.get("evidence", {})
        if not isinstance(evidence, dict):
            errors.append(f"{where}: evidence는 '파일:줄'을 키로 쓰는 객체여야 합니다")
            continue
        if "directive" in row:
            if any(key != row["directive"] for key in evidence):
                errors.append(f"{where}: evidence의 키는 directive의 위치여야 합니다")
            locate(where, row["directive"], evidence)
            continue
        if report.is_entries(row):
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
        if any(key not in locations for key in evidence):
            errors.append(f"{where}: evidence의 키는 locations에 있어야 합니다")
        for value in locations:
            locate(where, value, evidence)
        review = row.get("review")
        if review is not None:
            result = review.get("result") if isinstance(review, dict) else None
            if result not in report.REVIEWS:
                errors.append(f"{where}: review.result는 {', '.join(report.REVIEWS)} 중 하나여야 합니다")
                continue
            expected = "막힘" if result == report.REFUTED else "뚫림"
            if verdict != expected:
                errors.append(f"{where}: review가 {result}이면 verdict는 {expected}이어야 합니다")
                continue
            if result != report.UPHELD and not filled(review.get("note")):
                errors.append(f"{where}: {result}에는 review.note가 필요합니다")
            if result == report.REFUTED:
                blocking, quotes = review.get("locations"), review.get("evidence")
                if not isinstance(blocking, list) or not blocking or not isinstance(quotes, dict):
                    errors.append(f"{where}: 반박함에는 막는 코드의 review.locations와 review.evidence가 필요합니다")
                else:
                    for value in blocking:
                        locate(f"{where}: review", value, quotes)
        refuted = report.is_refuted(row)
        if verdict != "뚫림":
            if not filled(row.get("note")):
                errors.append(f"{where}: {verdict}에는 note가 필요합니다")
            if not refuted:
                continue
        for key in ("title",) if refuted else ("title", "fix", "test"):
            if not filled(row.get(key)):
                errors.append(f"{where}: {'반박한 지적' if refuted else '뚫림'}에는 {key}가 필요합니다")
        steps = row.get("path")
        if not isinstance(steps, list) or not steps:
            errors.append(f"{where}: {'반박한 지적' if refuted else '뚫림'}에는 path 배열이 필요합니다")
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


def secret_values(filename, text):
    """결과 파일에 다시 나오면 안 되는 값."""
    if SECRET_NAME.search(text):
        for groups in LITERAL.findall(text):
            value = "".join(groups)
            if secret_like(value):
                yield value
    for start, end in literal_spans(text):
        yield text[start:end]
    for start, end in config_spans(filename, text):
        if not WORDS.fullmatch(text[start:end]):
            yield text[start:end]


def strings(data):
    if isinstance(data, str):
        yield data
    elif isinstance(data, dict):
        for key, value in data.items():
            yield from strings(key)
            yield from strings(value)
    elif isinstance(data, list):
        for value in data:
            yield from strings(value)


def unescaped(line):
    """JSON 이스케이프를 푼 글도 함께 본다."""
    try:
        return "\n".join([line, *strings(json.loads(line))])
    except ValueError:
        return line


def check_secrets(run_dir, cited):
    """값은 출력하지 않는다."""
    errors = []
    literals = {}
    root_files = sorted(cited)
    for path in root_files:
        for number, line in enumerate(source_lines(path), 1):
            text = line.decode("utf-8", errors="replace").rstrip("\r")
            for value in secret_values(path.name, text):
                literals.setdefault(value, f"{path.name}:{number}")
    for name in OUTPUTS:
        path = Path(run_dir) / name
        if not path.is_file():
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
            for kind, pattern in SECRET_FORMATS:
                if any(format_spans(pattern, line)):
                    errors.append(f"{name}:{number}: 비밀값 형식이 있습니다 ({kind})")
            text = unescaped(line) if name.endswith((".json", ".jsonl")) else line
            for value, origin in literals.items():
                if value in text:
                    errors.append(f"{name}:{number}: 대상 코드 {origin}의 비밀값으로 보이는 글이 있습니다")
    return errors


def check(run_dir, rendered=True):
    run_dir = Path(run_dir)
    run = report.load_run(run_dir)
    rows, errors = read_rows(run_dir)
    data_errors, cited = check_data(run, rows)
    errors += data_errors
    errors += check_impact(run, rows)
    errors += check_precondition(run, rows)
    errors += check_entries(run, rows)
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
