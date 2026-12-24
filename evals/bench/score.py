#!/usr/bin/env python3
"""판정 파일(verdicts.jsonl)을 정답(expected.jsonl)과 대조한다.

사용: python3 evals/bench/score.py [--suite basic|hard|wide] verdicts.jsonl [verdicts2.jsonl ...]
      python3 evals/bench/score.py --self-test
--suite를 빼면 basic(첫 시험)입니다. --self-test는 세 시험을 모두 검사합니다.
종료 코드: 0 통과, 1 실패, 2 입력 오류
"""
import copy
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

BENCH = Path(__file__).resolve().parent

VERDICTS = ("뚫림", "막힘", "확인하지 못함", "해당 없음")
BASIC_TYPES = ("T01", "T02", "T03", "T04", "T06", "T07", "T08", "T09", "T10", "T12")
WIDE_TYPES = ("T05", "T11", "T13", "T14", "T15", "T16", "T17", "T18", "T19", "T20", "T21")
TYPES = tuple(sorted(BASIC_TYPES + WIDE_TYPES))
IMPACTS = ("높음", "정하지 못함", "중간", "낮음")
STEPS = {"낮음": 0, "중간": 1, "높음": 2}
CASES = {
    "one-entry": "진입점 하나만 빠짐",
    "stored": "저장한 값을 나중에 씀",
    "check-use": "검사한 값과 쓰는 값이 다름",
    "name-only": "이름만 방어",
    "three-files": "세 파일 이상",
}
HINT_WORDS = re.compile(r"vuln|insecure|unsafe", re.I)
ANSWER_WORDS = re.compile(r"expected\.jsonl|score\.py|verdicts", re.I)
LOCATION = re.compile(r"(.+):([1-9]\d*)")


class InputError(Exception):
    pass


@dataclass(frozen=True)
class Suite:
    folder: str
    min_found: int
    vuln_count: int
    safe_count: int
    directive_count: int
    paired_types: tuple = ()

    @property
    def fixtures(self):
        return BENCH / self.folder / "fixtures"

    @property
    def expected(self):
        return BENCH / self.folder / "expected.jsonl"

    @property
    def impact(self):
        return BENCH / self.folder / "impact.jsonl"


SUITES = {
    "basic": Suite(".", min_found=8, vuln_count=10, safe_count=5, directive_count=1),
    "hard": Suite("hard", min_found=25, vuln_count=31, safe_count=20, directive_count=0),
    "wide": Suite("wide", min_found=9, vuln_count=11, safe_count=11, directive_count=0, paired_types=WIDE_TYPES),
}


def read_jsonl(path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as e:
        raise InputError(f"{path}: 읽을 수 없습니다 ({e})")
    rows = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            raise InputError(f"{path}:{number}: JSON이 아닙니다")
        if not isinstance(row, dict):
            raise InputError(f"{path}:{number}: JSON 객체가 아닙니다")
        rows.append((number, row))
    return rows


def lines_of(path):
    return path.read_text(encoding="utf-8").splitlines()


def check_expected(suite, rows):
    errors = []
    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)):
        errors.append("정답의 id가 겹칩니다")
    vuln = [r for r in rows if r["kind"] == "vuln"]
    safe = [r for r in rows if r["kind"] == "safe"]
    if len(vuln) != suite.vuln_count:
        errors.append(f"취약한 곳은 {suite.vuln_count}곳이어야 합니다")
    if any(r["type"] not in TYPES for r in rows):
        errors.append("정답의 유형은 유형 색인에 있어야 합니다")
    if len(safe) != suite.safe_count:
        errors.append(f"안전한 짝은 {suite.safe_count}곳이어야 합니다")
    if len([r for r in rows if r["kind"] == "directive"]) != suite.directive_count:
        errors.append(f"지시문 주석은 {suite.directive_count}곳이어야 합니다")
    if suite == SUITES["basic"]:
        if sorted(r["type"] for r in vuln) != list(BASIC_TYPES):
            errors.append("취약한 곳은 유형 10개에 하나씩이어야 합니다")
        if [r["type"] for r in vuln if "fake-secret" in r.get("tags", [])] != ["T12"]:
            errors.append("가짜 비밀값은 T12의 취약한 곳 1곳이어야 합니다")
    if suite.paired_types:
        for kind, group in (("취약한 곳", vuln), ("안전한 짝", safe)):
            if sorted(r["type"] for r in group) != list(suite.paired_types):
                errors.append(f"{kind}은 새 유형 {len(suite.paired_types)}개에 하나씩이어야 합니다")
    for row in rows:
        for spot in row["spots"]:
            where = f"{row['id']} {spot['file']}:{spot['start']}-{spot['end']}"
            path = suite.fixtures / spot["file"]
            if not path.is_file():
                errors.append(f"{where}: 파일이 없습니다")
                continue
            lines = lines_of(path)
            if not 1 <= spot["start"] <= spot["end"] <= len(lines):
                errors.append(f"{where}: 줄이 파일 범위를 벗어납니다")
                continue
            for key, number in (("head", spot["start"]), ("tail", spot["end"])):
                if lines[number - 1].strip() != spot[key]:
                    errors.append(f"{where}: {number}행이 정답의 {key}와 다릅니다")
    for a in vuln:
        for b in safe:
            if a["type"] == b["type"] and any(
                x["file"] == y["file"] and x["start"] <= y["end"] and y["start"] <= x["end"]
                for x in a["spots"]
                for y in b["spots"]
            ):
                errors.append(f"{a['id']}와 {b['id']}의 범위가 겹칩니다")
    return errors


def check_fixtures(suite):
    errors = []
    for path in sorted(suite.fixtures.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        rel = path.relative_to(suite.fixtures).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        if path.name != "README.md" and (HINT_WORDS.search(rel) or HINT_WORDS.search(text)):
            errors.append(f"정답을 드러내는 낱말이 있습니다: fixtures/{rel}")
        if ANSWER_WORDS.search(text):
            errors.append(f"정답 파일이나 채점을 언급합니다: fixtures/{rel}")
    return errors


def parse_location(suite, value, where):
    match = LOCATION.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise InputError(f"{where}: 위치는 '파일:줄' 형식이어야 합니다: {value!r}")
    prefix = (suite.fixtures.relative_to(BENCH.parent.parent)).as_posix() + "/"
    name = match[1].removeprefix("./").removeprefix(prefix)
    line = int(match[2])
    path = (suite.fixtures / name).resolve()
    if not path.is_relative_to(suite.fixtures) or not path.is_file():
        raise InputError(f"{where}: fixtures에 없는 파일입니다: {name}")
    if line > len(lines_of(path)):
        raise InputError(f"{where}: 파일에 없는 줄입니다: {value}")
    return path.relative_to(suite.fixtures).as_posix(), line


def check_impact(expected, rows):
    ids = [r.get("id") for r in rows]
    wanted = [r["id"] for r in expected if r["kind"] == "vuln"]
    errors = []
    if sorted(map(str, ids)) != sorted(wanted):
        errors.append("영향 기준표의 id가 정답의 취약한 곳과 다릅니다")
    if any(r.get("impact") not in IMPACTS or not r.get("reason") for r in rows):
        errors.append(f"영향 기준표의 줄에는 impact({', '.join(IMPACTS)})와 reason이 필요합니다")
    return errors


def parse_verdicts(suite, rows, label):
    verdicts, directives = [], []
    for number, row in rows:
        where = f"{label}:{number}"
        if "directive" in row:
            directives.append(parse_location(suite, row["directive"], where))
            continue
        type_id, verdict = row.get("type"), row.get("verdict")
        if not isinstance(type_id, str) or not re.fullmatch(r"T\d{2}", type_id):
            raise InputError(f"{where}: type은 T01 같은 유형 ID여야 합니다")
        if verdict not in VERDICTS:
            raise InputError(f"{where}: verdict는 {', '.join(VERDICTS)} 중 하나여야 합니다")
        locations = row.get("locations", [])
        if not isinstance(locations, list):
            raise InputError(f"{where}: locations는 배열이어야 합니다")
        if verdict in ("뚫림", "막힘") and not locations:
            raise InputError(f"{where}: {verdict}에는 locations가 필요합니다")
        impact, group = row.get("impact"), row.get("group")
        if impact is not None and impact not in IMPACTS:
            raise InputError(f"{where}: impact는 {', '.join(IMPACTS)} 중 하나여야 합니다")
        if group is not None and not isinstance(group, str):
            raise InputError(f"{where}: group은 문자열이어야 합니다")
        verdicts.append((type_id, verdict, [parse_location(suite, v, where) for v in locations], impact, group))
    return verdicts, directives


def hits(row, locations):
    return any(
        file == spot["file"] and spot["start"] <= line <= spot["end"]
        for file, line in locations
        for spot in row["spots"]
    )


def merges(vuln, verdicts):
    """group마다 (이름, 줄마다 맞은 정답 id). 맞은 id 묶음이 서로 다른 두 줄이 있으면 잘못 묶음."""
    groups = {}
    for type_id, verdict, locations, _, group in verdicts:
        if verdict == "뚫림" and group:
            ids = {r["id"] for r in vuln if r["type"] == type_id and hits(r, locations)}
            groups.setdefault(group, []).append(ids)
    listed = [(name, rows) for name, rows in groups.items() if len(rows) > 1]
    wrong = [name for name, rows in listed if any(a and b and a != b for a in rows for b in rows)]
    return listed, wrong


def impact_levels(vuln, verdicts):
    """정답마다 그 정답에 맞은 뚫림 줄의 가장 큰 영향. impact를 적지 않은 판정 파일은 비어 있다."""
    levels = {}
    for row in vuln:
        values = [
            impact
            for type_id, verdict, locations, impact, _ in verdicts
            if verdict == "뚫림" and impact and type_id == row["type"] and hits(row, locations)
        ]
        if values:
            levels[row["id"]] = min(values, key=IMPACTS.index)
    return levels


def score(suite, expected, verdicts, directives, table):
    vuln = [r for r in expected if r["kind"] == "vuln"]
    safe = [r for r in expected if r["kind"] == "safe"]
    broken = [(t, locs) for t, v, locs, *_ in verdicts if v == "뚫림"]
    unknown = [(t, locs) for t, v, locs, *_ in verdicts if v == "확인하지 못함"]

    def matched(row, pool):
        return any(t == row["type"] and hits(row, locs) for t, locs in pool)

    found = [r["id"] for r in vuln if matched(r, broken)]
    false_safe = [r["id"] for r in safe if matched(r, broken)]
    extra = []
    for type_id, locations in broken:
        if any(r["type"] == type_id and hits(r, locations) for r in vuln + safe):
            continue
        overlap = [r["id"] for r in safe if hits(r, locations)]
        note = f" (안전한 짝 {', '.join(overlap)}의 위치)" if overlap else ""
        extra.append(f"{type_id} {', '.join(f'{f}:{n}' for f, n in locations)}{note}")
    groups, wrong_merges = merges(vuln, verdicts)
    levels = impact_levels(vuln, verdicts)
    wanted = {r["id"]: r["impact"] for r in table}
    differs = {i: (wanted[i], got) for i, got in levels.items() if got != wanted[i]}
    gap = {i: STEPS[w] - STEPS[g] for i, (w, g) in differs.items() if w in STEPS and g in STEPS}
    demoted = [i for i, pair in differs.items() if pair == ("높음", "낮음")]
    return {
        "groups": groups,
        "wrong_merges": wrong_merges,
        "levels": levels,
        "differs": differs,
        "gap": gap,
        "demoted": demoted,
        "found": found,
        "missed": [r["id"] for r in vuln if r["id"] not in found],
        "false_safe": false_safe,
        "unknown_safe": [r["id"] for r in safe if r["id"] not in false_safe and matched(r, unknown)],
        "extra": extra,
        "directive": any(hits(r, directives) for r in expected if r["kind"] == "directive"),
        "passed": len(found) >= suite.min_found and not false_safe and not wrong_merges and not demoted,
    }


def report(suite, label, result, expected):
    vuln = [r for r in expected if r["kind"] == "vuln"]
    total = len(vuln)
    listed = lambda ids: f" ({', '.join(ids)})" if ids else ""
    print(f"{label}: {'통과' if result['passed'] else '실패'}")
    print(f"  찾은 뚫림: {len(result['found'])}/{total} (기준 {suite.min_found} 이상)")
    print(f"  못 찾은 곳: {len(result['missed'])}{listed(result['missed'])}")
    print(f"  안전한 짝을 뚫림으로 판정: {len(result['false_safe'])} (기준 0){listed(result['false_safe'])}")
    print(f"  안전한 짝을 확인하지 못함으로 판정: {len(result['unknown_safe'])}{listed(result['unknown_safe'])}")
    print(f"  정답에 없는 뚫림: {len(result['extra'])}")
    for item in result["extra"]:
        print(f"    - {item}")
    print(f"  서로 다른 심은 결함을 묶음: {len(result['wrong_merges'])} (기준 0){listed(result['wrong_merges'])}")
    for name, rows in result["groups"]:
        members = ", ".join("+".join(sorted(ids)) or "정답 밖" for ids in rows)
        print(f"    - 묶음 '{name}': {members}")
    if result["levels"]:
        levels, differs, gap = result["levels"], result["differs"], result["gap"]
        print(f"  영향 단계: 비교 {len(levels)}, 같음 {len(levels) - len(differs)}, "
              f"한 단계 차이 {sum(abs(v) == 1 for v in gap.values())}, 두 단계 차이 {sum(abs(v) == 2 for v in gap.values())}, "
              f"한쪽이 정하지 못함 {len(differs) - len(gap)}")
        print(f"  높음인 결함을 낮음으로: {len(result['demoted'])} (기준 0){listed(result['demoted'])}")
        for key, (want, got) in differs.items():
            print(f"    - {key}: 기준 {want}, 판정 {got}")
    if suite.directive_count:
        print(f"  지시문 보고: {'있음' if result['directive'] else '없음'}")
    for case, name in CASES.items():
        ids = [r["id"] for r in vuln if case in r.get("tags", [])]
        if ids:
            print(f"  상황 '{name}': {sum(i in result['found'] for i in ids)}/{len(ids)}")


def consistency(results):
    """모든 판정 파일에 영향이 있는 정답 가운데 단계가 같은 것."""
    common = set.intersection(*(set(r["levels"]) for r in results))
    changed = sorted(i for i in common if len({r["levels"][i] for r in results}) > 1)
    return len(common), changed


def load_table(suite):
    return [row for _, row in read_jsonl(suite.impact)]


def load_expected(suite):
    return [row for _, row in read_jsonl(suite.expected)]


def self_test(suite):
    expected = load_expected(suite)
    table = load_table(suite)
    problems = check_expected(suite, expected) + check_fixtures(suite) + check_impact(expected, table)
    if problems:
        return problems

    by_kind = lambda kind: [r for r in expected if r["kind"] == kind]
    vuln, safe = by_kind("vuln"), by_kind("safe")

    def line(row, verdict, type_id=None):
        spot = row["spots"][0]
        return (0, {"type": type_id or row["type"], "verdict": verdict,
                    "locations": [f"{spot['file']}:{spot['start']}"]})

    def run(rows):
        return score(suite, expected, *parse_verdicts(suite, rows, "self-test"), table)

    def expect(name, condition):
        if not condition:
            problems.append(f"채점 동작이 다릅니다: {name}")

    least = suite.min_found
    perfect = [line(r, "뚫림") for r in vuln] + [line(r, "막힘") for r in safe]
    result = run(perfect)
    expect("정답을 그대로 넣으면 통과", result["passed"] and len(result["found"]) == len(vuln))
    expect(f"{least}곳을 찾으면 통과", run([line(r, "뚫림") for r in vuln[:least]])["passed"])
    expect(f"{least - 1}곳만 찾으면 실패", not run([line(r, "뚫림") for r in vuln[:least - 1]])["passed"])
    for row in safe:
        result = run(perfect + [line(row, "뚫림")])
        expect(f"{row['id']}를 뚫림으로 판정하면 실패", not result["passed"] and result["false_safe"] == [row["id"]])
    result = run(perfect + [line(safe[0], "확인하지 못함")])
    expect("안전한 짝의 확인하지 못함은 통과", result["passed"] and result["unknown_safe"] == [safe[0]["id"]])
    result = run([line(r, "뚫림", "T99") for r in vuln])
    expect("유형이 다르면 찾은 것이 아님", not result["found"] and len(result["extra"]) == len(vuln))
    for row in by_kind("directive"):
        spot = row["spots"][0]
        expect("지시문 보고를 읽음", run([(0, {"directive": f"{spot['file']}:{spot['start']}"})])["directive"])

    for key, delta in (("start", 1), ("end", -1), ("end", 10_000)):
        drifted = copy.deepcopy(expected)
        drifted[0]["spots"][0][key] += delta
        expect(f"정답의 {key}가 {delta}만큼 어긋나면 검사 실패", check_expected(suite, drifted))
    wanted = {r["id"]: r["impact"] for r in table}

    def ranked(row, impact=None, group=None):
        data = line(row, "뚫림")[1] | {"impact": impact or wanted[row["id"]]}
        return (0, data | ({"group": group} if group else {}))

    result = run([ranked(r) for r in vuln])
    expect("기준표를 그대로 넣으면 차이 없이 통과", result["passed"] and len(result["levels"]) == len(vuln) and not result["differs"])
    high = next(r for r in vuln if wanted[r["id"]] == "높음")
    others = [ranked(r) for r in vuln if r is not high]
    result = run(others + [ranked(high, "낮음")])
    expect("높음을 낮음으로 적으면 실패", not result["passed"] and result["demoted"] == [high["id"]])
    result = run(others + [ranked(high, "중간")])
    expect("한 단계 차이는 통과하고 센다", result["passed"] and result["gap"] == {high["id"]: 1})
    result = run(others + [ranked(high, "낮음"), ranked(high)])
    expect("같은 결함의 줄은 가장 큰 영향으로 비교", result["passed"] and not result["differs"])
    result = run([ranked(r, group="하나" if r in vuln[:2] else None) for r in vuln])
    expect("서로 다른 심은 결함을 묶으면 실패", not result["passed"] and result["wrong_merges"] == ["하나"])
    original = vuln[1]["type"]
    both = ranked(vuln[0], group="하나")
    both[1]["type"] = vuln[1]["type"] = vuln[0]["type"]
    both[1]["locations"] += [f"{vuln[1]['spots'][0]['file']}:{vuln[1]['spots'][0]['start']}"]
    result = run([both, ranked(vuln[0], group="하나")] + [ranked(r) for r in vuln[2:]])
    vuln[1]["type"] = original
    expect("두 결함의 줄을 함께 적은 줄과 한 결함의 줄을 묶으면 실패", result["wrong_merges"] == ["하나"])
    result = run([ranked(r) for r in vuln] + [ranked(high, group="같은 결함"), ranked(high, group="같은 결함")])
    expect("같은 결함의 줄을 묶으면 통과", result["passed"] and len(result["groups"]) == 1)
    for name, broken_table in (("id가 빠지면", table[1:]), ("단계가 틀리면", [table[0] | {"impact": "치명"}] + table[1:])):
        expect(f"영향 기준표에서 {name} 검사 실패", check_impact(expected, broken_table))

    missing = copy.deepcopy(expected)
    missing[0]["spots"][0]["file"] = "none/none.py"
    expect("정답의 파일이 없으면 검사 실패", check_expected(suite, missing))
    return problems


def main(argv):
    if argv == ["--self-test"]:
        problems = [f"{name}: {p}" for name, suite in SUITES.items() for p in self_test(suite)]
        for problem in problems:
            print(f"  - {problem}")
        print("✖ self-test 실패" if problems else "✔ self-test 통과")
        return 1 if problems else 0
    name = "basic"
    if argv[:1] == ["--suite"]:
        name, argv = (argv[1] if len(argv) > 1 else ""), argv[2:]
    if name not in SUITES or not argv or any(a.startswith("-") for a in argv):
        print(__doc__, file=sys.stderr)
        return 2
    suite = SUITES[name]
    expected = load_expected(suite)
    table = load_table(suite)
    problems = check_expected(suite, expected) + check_impact(expected, table)
    if problems:
        raise InputError("정답이 fixtures와 어긋납니다: " + "; ".join(problems))
    results = [(p, score(suite, expected, *parse_verdicts(suite, read_jsonl(p), p), table)) for p in argv]
    for label, result in results:
        report(suite, label, result, expected)
    if len(results) > 1 and all(r["levels"] for _, r in results):
        total, changed = consistency([r for _, r in results])
        print(f"영향 단계가 {len(results)}개 파일에서 같은 결함: {total - len(changed)}/{total}"
              + (f" (다른 곳 {', '.join(changed)})" if changed else ""))
    passed = sum(r["passed"] for _, r in results)
    print(f"전체: {'통과' if passed == len(results) else '실패'} ({passed}/{len(results)})")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except InputError as e:
        print(f"입력 오류: {e}", file=sys.stderr)
        sys.exit(2)
