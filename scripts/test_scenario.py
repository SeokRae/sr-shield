#!/usr/bin/env python3
"""scenario 스킬의 결과 스크립트를 모델 없이 시험한다.

사용: python3 scripts/test_scenario.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "skills" / "scenario" / "scripts"
HOSTILE_NAME = "<img src=x onerror=alert(1)>.txt"
CODE = [
    "def first(user):",
    "    return store.load_record(user.id)",
    "",
    "def second(key):",
    "    value = store.load_shared(key)",
    "    check(value)",
    "    });",
    "    go(1)",
    "def third(user):",
    "    return store.load_record(user.id)",
]
HOSTILE_TEXT = '<script>alert(1)</script> "따옴표" ![그림](https://example.invalid/a.png)'
FAKE_SECRET = "fake-value-0000-for-test"
ALLOWED_TAGS = {
    "html", "head", "meta", "link", "title", "style", "body", "main", "h1", "h2", "h3", "div", "p", "strong",
    "ul", "ol", "li", "span", "b", "a", "code", "details", "summary",
}


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.urls = set(), []

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag)
        self.urls += [value for name, value in attrs if name in ("href", "src")]


class ScenarioScripts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name).resolve()
        self.root = self.temp / "target"
        self.root.mkdir()
        (self.root / HOSTILE_NAME).write_text("first line\nsecond line\n", encoding="utf-8")
        (self.root / "conf.py").write_text(f'SECRET_KEY = "{FAKE_SECRET}"\n', encoding="utf-8")
        (self.root / "app.py").write_text("\n".join(CODE) + "\n", encoding="utf-8")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "init")
        self.env = {**os.environ, "XDG_STATE_HOME": str(self.temp / "state")}

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True, text=True).stdout

    def script(self, name, *args, code=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / name), *args], cwd=self.root, env=self.env, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def start(self, *args):
        out = self.script("runs.py", "start", *args)
        return Path(next(l for l in out.splitlines() if l.startswith("결과 폴더: ")).split(": ", 1)[1])

    def rows(self, **change):
        at = f"{HOSTILE_NAME}:2"
        row = {
            "type": "T01", "verdict": "뚫림", "locations": [at], "title": HOSTILE_TEXT,
            "path": [{"at": at, "note": HOSTILE_TEXT}], "fix": HOSTILE_TEXT, "test": HOSTILE_TEXT,
            "impact": "높음", "impact_reason": HOSTILE_TEXT, "precondition": "없음",
        }
        row.update(change)
        row.setdefault("evidence", {v: self.line(v) for v in row["locations"]})
        directive = {"directive": "conf.py:1", "evidence": {"conf.py:1": "SECRET_KEY ="}}
        counted = {"type": "T01", "entries": {"seen": 1, "total": 1}}
        return [row, {"type": "T06", "verdict": "해당 없음", "note": HOSTILE_TEXT}, directive, counted]

    def line(self, location):
        name, number = location.rsplit(":", 1)
        lines = (self.root / name).read_text(encoding="utf-8").splitlines()
        return lines[int(number) - 1] if int(number) <= len(lines) else "missing line"

    def cite(self, run_dir, location, quote, code):
        rows = self.rows(locations=[location], path=[{"at": location, "note": "n"}], evidence={location: quote})
        self.write(run_dir, rows)
        return self.script("check_report.py", str(run_dir), code=code)

    def write(self, run_dir, rows):
        text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        (run_dir / "verdicts.jsonl").write_text(text, encoding="utf-8")

    def finished(self):
        run_dir = self.start("--types", "T01,T06")
        self.write(run_dir, self.rows())
        self.script("runs.py", "finish", str(run_dir))
        return run_dir

    def test_results_stay_out_of_git(self):
        run_dir = self.finished()
        self.assertTrue(run_dir.is_relative_to(self.root / ".sr-shield" / "runs"))
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all"), "")
        self.script("check_report.py", str(run_dir))

    def test_names_and_notes_are_text(self):
        run_dir = self.finished()
        page = (run_dir / "report.html").read_text(encoding="utf-8")
        parser = Tags()
        parser.feed(page)
        self.assertLessEqual(parser.tags, ALLOWED_TAGS)
        self.assertEqual([u for u in parser.urls if not u.startswith(("#", "data:,"))], [])
        self.assertIn("&lt;img src=x onerror=alert(1)&gt;", page)
        self.assertIn("독립 검증 없음", page)
        markdown = (run_dir / "report.md").read_text(encoding="utf-8")
        self.assertNotIn("<img", markdown)
        self.assertNotIn("<script", markdown)
        self.assertNotRegex(markdown, r"(?<!\\)\]\(")

    def test_missing_line_fails(self):
        run_dir = self.finished()
        self.write(run_dir, self.rows(locations=[f"{HOSTILE_NAME}:99"]))
        self.assertIn("파일에 없는 줄", self.script("check_report.py", str(run_dir), code=1))

    def test_shifted_line_fails_and_names_the_line(self):
        run_dir = self.finished()
        quote = "value = store.load_shared(key)"
        for wrong in (4, 6, 10):
            out = self.cite(run_dir, f"app.py:{wrong}", quote, 1)
            self.assertIn("이 글이 있는 줄: 5\n", out)
            self.assertNotIn(quote, out)
        out = self.cite(run_dir, "app.py:5", "store.load_record(user.id)", 1)
        self.assertIn("이 글이 있는 줄: 2, 10\n", out)
        self.assertIn("다른 줄에도", self.cite(run_dir, "app.py:5", "value = store.remove(key)", 1))

    def test_quote_ignores_indent_and_stays_out_of_reports(self):
        run_dir = self.start("--types", "T01,T06")
        at = "app.py:5"
        self.write(run_dir, self.rows(locations=[at], path=[{"at": at, "note": "n"}],
                                      evidence={at: "\tvalue  =  store.load_shared(key)  "}))
        self.script("runs.py", "finish", str(run_dir))
        for name in ("report.md", "report.html"):
            self.assertNotIn("load_shared", (run_dir / name).read_text(encoding="utf-8").replace("\\_", "_"))

    def test_weak_or_missing_quote_fails(self):
        run_dir = self.finished()
        for line, quote in ((3, " "), (7, "});"), (5, "value"), (2, "return ")):
            out = self.cite(run_dir, f"app.py:{line}", quote, 1)
            self.assertRegex(out, "너무 짧|evidence에 없")
        self.assertNotIn("근거 글", self.cite(run_dir, "app.py:8", "go(1)", 1))
        rows = self.rows()
        del rows[0]["evidence"]
        del rows[2]["evidence"]
        self.write(run_dir, rows)
        self.assertEqual(self.script("check_report.py", str(run_dir), code=1).count("evidence에 없습니다"), 2)

    def test_secret_line_is_cited_by_name_only(self):
        run_dir = self.start("--types", "T01,T06")
        self.write(run_dir, self.rows(locations=["conf.py:1"], path=[{"at": "conf.py:1", "note": "상수"}],
                                      evidence={"conf.py:1": "SECRET_KEY ="}))
        self.script("runs.py", "finish", str(run_dir))
        for quote in (f'SECRET_KEY = "{FAKE_SECRET}"', f'SECRET_KEY = "{FAKE_SECRET[:10]}'):
            out = self.cite(run_dir, "conf.py:1", quote, 1)
            self.assertIn("비밀값", out)
            self.assertNotIn(FAKE_SECRET[:10], out)

    def test_joined_variables_are_not_a_secret(self):
        (self.root / "join.js").write_text(
            "const key = `${folder.id}/${title}`;\nconst token = `${user}:fake-fixed-part-0000`;\nrows = db.run(sql, (f\"%{keyword}%\",))\n", encoding="utf-8")
        run_dir = self.finished()
        self.assertNotIn("비밀값", self.cite(run_dir, "join.js:1", "const key = `${folder.id}/${title}`", 1))
        self.assertNotIn("비밀값", self.cite(run_dir, "join.js:3", 'db.run(sql, (f"%{keyword}%",))', 1))
        self.assertIn("비밀값", self.cite(run_dir, "join.js:2", "`${user}:fake-fixed-part-0000`", 1))

    def add(self, name, text):
        (self.root / name).write_text(text, encoding="utf-8")

    def test_unquoted_and_spaced_secrets_are_cited_by_name_only(self):
        value = "Zx9-qLm42-tRv77"
        phrase = f"four words {value}"
        cases = (
            (".env", f"DB_PASSWORD={value}", "DB_PASSWORD=", value),
            ("app.yml", f"  password: {value}  # db", "password:", value),
            ("short.yaml", f"  pwd: {value}", "pwd:", value),
            ("app.properties", f"db.password={value}", "db.password=", value),
            ("prod.env", f"DB_PASSWORD_PROD={value}", "DB_PASSWORD_PROD=", value),
            ("run.sh", f"export API_TOKEN={value}", "export API_TOKEN=", value),
            ("Dockerfile", f"ENV API_KEY {value}", "ENV API_KEY", value),
            ("compose.yml", f"  - SECRET_KEY={value}", "- SECRET_KEY=", value),
            ("spaced.py", f'PASSPHRASE = "{phrase}"', "PASSPHRASE =", phrase),
            ("spaced.yml", f"password: {phrase}", "password:", phrase),
            ("quoted.env", f'DB_PASS="{phrase}"', "DB_PASS=", phrase),
        )
        for name, line, *_ in cases:
            self.add(name, line + "\n")
        run_dir = self.finished()
        for name, line, prefix, secret in cases:
            with self.subTest(name):
                at, line = f"{name}:1", line.strip()
                self.report(run_dir, at, prefix)
                for quote in (line, line[: line.index(secret) + 6]):
                    out = self.cite(run_dir, at, quote, 1)
                    self.assertIn("비밀값", out)
                    self.assertNotIn(secret[:6], out)

    def report(self, run_dir, location, quote):
        self.write(run_dir, self.rows(locations=[location], path=[{"at": location, "note": "n"}],
                                      evidence={location: quote}))
        self.script("runs.py", "finish", str(run_dir))
        return True

    def test_unquoted_secret_in_any_field_fails(self):
        value = 'Zx9-qLm42\\tRv77'
        self.add(".env", f"DB_PASSWORD={value}\n")
        run_dir = self.finished()
        at = ".env:1"
        base = {"locations": [at], "path": [{"at": at, "note": "n"}], "evidence": {at: "DB_PASSWORD="}}
        leak = f"값 {value}"
        for change in ({"title": leak}, {"note": leak}, {"fix": leak}, {"test": leak},
                       {"path": [{"at": at, "note": leak}]}):
            with self.subTest(change):
                self.write(run_dir, self.rows(**{**base, **change}))
                out = self.script("check_report.py", str(run_dir), code=1)
                self.assertIn("비밀값", out)
                self.assertNotIn("Zx9", out)

    def test_code_and_placeholders_are_not_secrets(self):
        cases = {
            "code.py": [
                "token = request.headers.get(name)", "password = hash_password(raw_password)",
                "api_key: Optional[str] = None", 'secret = os.environ["APP_SECRET"]', 'password = ""',
                'password = "<your-password>"', 'raise AuthError("invalid token signature")',
                'TOKEN_EXPIRED = "token has expired now"', "cache_key = user.id",
                'LABELS = {"password": "Enter your password"}', 'MESSAGES = {"token": "다시 로그인하세요"}',
            ],
            "code.ts": ["password: string;", "const token = await issueToken(user);"],
            "conf.yml": [
                "password: ${DB_PASSWORD}", "token: ${{ secrets.DEPLOY_TOKEN }}", "password: <change this>",
                "id-token: write", "secret_key: changeme", "client_secret:", "token_url: https://example.invalid/t",
                "password_min_length: 12",
            ],
            "env.sh": ['API_TOKEN="$(cat token.txt)"', "export PASSWORD=$1"],
        }
        for name, lines in cases.items():
            self.add(name, "\n".join(lines) + "\n")
        run_dir = self.finished()
        for name, lines in cases.items():
            for number, line in enumerate(lines, 1):
                with self.subTest(line):
                    at = f"{name}:{number}"
                    self.report(run_dir, at, line)

    def test_secret_fails_without_printing_it(self):
        run_dir = self.finished()
        marker = "AKIA" + "A" * 16
        for value in (marker, FAKE_SECRET):
            self.write(run_dir, self.rows(note=f"값은 {value} 입니다", locations=["conf.py:1"],
                                          path=[{"at": "conf.py:1", "note": "상수"}]))
            out = self.script("check_report.py", str(run_dir), code=1)
            self.assertIn("비밀값", out)
            self.assertNotIn(value, out)
            self.script("runs.py", "finish", str(run_dir), code=1)
            self.assertFalse((run_dir / "report.html").exists())

    def test_edited_report_fails(self):
        for name in ("report.html", "report.md"):
            run_dir = self.finished()
            with (run_dir / name).open("a", encoding="utf-8") as f:
                f.write("x\n")
            self.assertIn("다릅니다", self.script("check_report.py", str(run_dir), code=1))

    def test_type_without_verdict_or_outside_scope_fails(self):
        run_dir = self.finished()
        self.write(run_dir, self.rows()[:1])
        self.assertIn("판정이 없는 유형", self.script("check_report.py", str(run_dir), code=1))
        self.write(run_dir, self.rows() + [{"type": "T08", "verdict": "막힘", "locations": ["conf.py:1"], "note": "n"}])
        self.assertIn("범위 밖의 유형", self.script("check_report.py", str(run_dir), code=1))

    def reviewed(self, result, **change):
        rows = self.rows(**change)
        review = {"result": result, "note": HOSTILE_TEXT}
        if result == "반박함":
            rows[0].update(verdict="막힘", note="검증에서 반박")
            review.update(locations=["app.py:6"], evidence={"app.py:6": "check(value)"})
        rows[0]["review"] = review
        return rows

    def test_refuted_claim_stays_in_report_with_blocking_line(self):
        run_dir = self.finished()
        self.write(run_dir, self.reviewed("반박함"))
        out = self.script("runs.py", "finish", str(run_dir))
        self.assertIn("뚫림 경로: 0건", out)
        self.assertIn("반박함 1", out)
        for name in ("report.md", "report.html"):
            text = (run_dir / name).read_text(encoding="utf-8")
            for part in ("검증에서 반박한 지적 1건", "반박한 주장", "app.py:6"):
                self.assertIn(part, text)
            self.assertNotIn("독립 검증 없음", text)
            self.assertNotIn("<script", text)

    def test_refutation_needs_a_real_blocking_line(self):
        run_dir = self.finished()
        for change in ({"locations": []}, {"evidence": {}}, {"evidence": {"app.py:6": "not in that line"}},
                       {"locations": ["app.py:99"]}, {"note": " "}):
            with self.subTest(change):
                rows = self.reviewed("반박함")
                rows[0]["review"].update(change)
                self.write(run_dir, rows)
                self.script("check_report.py", str(run_dir), code=1)

    def test_review_and_verdict_must_agree(self):
        run_dir = self.finished()
        refuted_but_broken = self.reviewed("반박함")
        refuted_but_broken[0]["verdict"] = "뚫림"
        upheld_but_blocked = self.reviewed("반박하지 못함")
        upheld_but_blocked[0].update(verdict="막힘", note="n")
        for rows in (refuted_but_broken, upheld_but_blocked, self.reviewed("아마 아님")):
            self.write(run_dir, rows)
            self.script("check_report.py", str(run_dir), code=1)

    def test_report_says_how_far_review_went(self):
        run_dir = self.finished()
        self.assertIn("독립 검증 없음", (run_dir / "report.md").read_text(encoding="utf-8"))
        self.write(run_dir, self.reviewed("판단할 수 없음"))
        self.script("runs.py", "finish", str(run_dir))
        for name in ("report.md", "report.html"):
            self.assertIn("(검증: 판단할 수 없음)", (run_dir / name).read_text(encoding="utf-8"))
        self.write(run_dir, self.reviewed("반박하지 못함") + self.rows()[:1])
        self.assertIn("검증하지 않음 1", self.script("runs.py", "finish", str(run_dir)))

    def broken(self, line, impact, title):
        at = f"app.py:{line}"
        return self.rows(locations=[at], path=[{"at": at, "note": "n"}], title=title, impact=impact,
                         impact_reason=f"이유 {title}", fix=title)[0]

    def others(self):
        rows = self.rows()
        return [rows[1], rows[3]]

    def ranked(self):
        return [
            self.broken(1, "낮음", "기록 없음"),
            self.broken(2, "중간", "첫 중간"),
            self.broken(5, "높음", "남의 권한"),
            self.broken(9, "정하지 못함", "설정에 달림"),
            self.broken(10, "중간", "둘째 중간"),
        ] + self.others()

    def test_impact_orders_findings_and_folds_low(self):
        run_dir = self.start("--types", "T01,T06")
        self.write(run_dir, self.ranked())
        out = self.script("runs.py", "finish", str(run_dir))
        self.assertIn("뚫림 5건. 영향: 높음 1, 정하지 못함 1, 중간 2, 낮음 1", out)
        table = [line for line in out.splitlines() if re.match(r"\| (높음|중간|낮음|정하지 못함) ", line)]
        self.assertEqual([line.split("|")[1].strip() for line in table], ["높음", "정하지 못함", "중간", "중간"])
        self.assertIn("영향 낮음 1건(T01)", out)
        for name, fold in (("report.md", "<summary>영향 낮음 1건"), ("report.html", "<summary>영향 낮음 1건")):
            text = (run_dir / name).read_text(encoding="utf-8")
            before, after = text.split(fold)
            self.assertIn("뚫림 5건", before)
            titles = ("남의 권한", "설정에 달림", "첫 중간", "둘째 중간")
            order = [before.index(t) for t in titles]
            self.assertEqual(order, sorted(order))
            self.assertNotIn("기록 없음", before)
            self.assertIn("기록 없음", after)

    def test_only_low_is_not_folded_away(self):
        run_dir = self.start("--types", "T01,T06")
        self.write(run_dir, [self.broken(1, "낮음", "기록 없음")] + self.others())
        out = self.script("runs.py", "finish", str(run_dir))
        self.assertIn("| 낮음 | 1 |", out)
        self.assertIn("<details open><summary>영향 낮음 1건", (run_dir / "report.html").read_text(encoding="utf-8"))

    def test_impact_format_is_checked(self):
        run_dir = self.start("--types", "T01,T06")
        base = self.ranked()
        cases = (
            ({"impact": None}, "impact가 필요"),
            ({"impact": "치명"}, "중 하나여야"),
            ({"impact_reason": " "}, "impact_reason이 필요"),
        )
        for change, message in cases:
            with self.subTest(change):
                rows = json.loads(json.dumps(base))
                rows[0].update(change)
                rows[0] = {k: v for k, v in rows[0].items() if v is not None}
                self.write(run_dir, rows)
                self.assertIn(message, self.script("check_report.py", str(run_dir), code=1))

    def test_rows_without_impact_from_an_older_run_still_render(self):
        run_dir = self.start("--types", "T01,T06")
        self.older(run_dir, "impact", "precondition", "entries")
        rows = self.rows()[:3]
        del rows[0]["impact"], rows[0]["impact_reason"], rows[0]["precondition"]
        self.write(run_dir, rows)
        out = self.script("runs.py", "finish", str(run_dir))
        self.assertIn("뚫림 1건", out)
        for name in ("report.md", "report.html"):
            text = (run_dir / name).read_text(encoding="utf-8")
            for word in ("영향", "선행 조건", "진입점 1", "일부만 본 유형"):
                self.assertNotIn(word, text)

    def older(self, run_dir, *fields):
        run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        for field in fields:
            del run[field]
        (run_dir / "run.json").write_text(json.dumps(run), encoding="utf-8")

    def test_run_from_before_entry_counts_keeps_blocked(self):
        run_dir = self.start("--types", "T01,T06")
        self.older(run_dir, "precondition", "entries")
        rows = self.rows()[:3]
        del rows[0]["precondition"]
        rows[0].update(verdict="막힘", note="n")
        self.write(run_dir, rows)
        self.script("runs.py", "finish", str(run_dir))

    def test_broken_needs_a_precondition(self):
        run_dir = self.start("--types", "T01,T06")
        for value in (None, " ", 3):
            with self.subTest(value):
                rows = self.rows(precondition=value)
                if value is None:
                    del rows[0]["precondition"]
                self.write(run_dir, rows)
                self.assertIn("precondition이 필요", self.script("check_report.py", str(run_dir), code=1))

    def test_precondition_is_shown_as_text(self):
        run_dir = self.start("--types", "T01,T06")
        self.write(run_dir, self.rows(precondition="끝난 접수 " + HOSTILE_TEXT))
        out = self.script("runs.py", "finish", str(run_dir))
        self.assertIn("(선행 조건 있음)", out)
        for name in ("report.md", "report.html"):
            text = (run_dir / name).read_text(encoding="utf-8")
            self.assertIn("선행 조건: 끝난 접수", text)
            self.assertNotIn("<script", text)
        self.write(run_dir, self.rows())
        self.assertNotIn("(선행 조건 있음)", self.script("runs.py", "finish", str(run_dir)))

    def counted(self, seen, total, verdict="막힘"):
        rows = self.rows()[:3]
        if verdict != "뚫림":
            rows[0].update(verdict=verdict, note="n")
        return rows + [{"type": "T01", "entries": {"seen": seen, "total": total}}]

    def test_entry_counts_are_required_and_well_formed(self):
        run_dir = self.start("--types", "T01,T06")
        self.write(run_dir, self.rows()[:3])
        self.assertIn("진입점 수 줄이 없습니다", self.script("check_report.py", str(run_dir), code=1))
        for seen, total in ((2, 1), (-1, 1), (True, 1), ("1", 1), (None, 1), (1, "all")):
            with self.subTest((seen, total)):
                self.write(run_dir, self.counted(seen, total, "뚫림"))
                self.assertIn("entries는", self.script("check_report.py", str(run_dir), code=1))
        self.write(run_dir, self.counted(1, 1) + [{"type": "T01", "entries": {"seen": 1, "total": 1}}])
        self.assertIn("하나여야", self.script("check_report.py", str(run_dir), code=1))
        self.write(run_dir, self.counted(0, 3, "뚫림"))
        self.assertIn("seen은 1 이상", self.script("check_report.py", str(run_dir), code=1))
        self.write(run_dir, self.counted(1, 1) + [{"type": "T08", "entries": {"seen": 1, "total": 1}}])
        self.assertIn("범위의 유형이 아닙니다", self.script("check_report.py", str(run_dir), code=1))

    def test_blocked_needs_every_entry_seen(self):
        run_dir = self.start("--types", "T01,T06")
        for seen, total in ((2, 3), (0, 0), (1, None)):
            with self.subTest((seen, total)):
                self.write(run_dir, self.counted(seen, total))
                self.assertIn("막힘이 아닙니다", self.script("check_report.py", str(run_dir), code=1))
                self.write(run_dir, self.counted(seen, total) + [{"type": "T01", "verdict": "확인하지 못함", "note": "n"}])
                self.script("runs.py", "finish", str(run_dir))
        self.write(run_dir, self.counted(3, 3))
        self.script("runs.py", "finish", str(run_dir))

    def test_partial_coverage_is_shown(self):
        run_dir = self.start("--types", "T01,T06")
        self.write(run_dir, self.counted(3, 12, "뚫림"))
        out = self.script("runs.py", "finish", str(run_dir))
        self.assertIn("일부만 본 유형(본 진입점/전체): T01 3/12.", out)
        for name in ("report.md", "report.html"):
            text = (run_dir / name).read_text(encoding="utf-8")
            self.assertIn("일부만 본 유형", text)
            self.assertIn("(진입점 3/12)", text)
        self.assertIn("남긴 진입점 T01: 이름을 적지 않았습니다", out)
        rows = self.counted(3, 12, "뚫림")
        rows[-1]["left"] = ["GET /a, GET /b: 읽지 못함"]
        self.write(run_dir, rows)
        self.assertIn("남긴 진입점 T01: GET /a, GET /b: 읽지 못함", self.script("runs.py", "finish", str(run_dir)))
        for name in ("report.md", "report.html"):
            self.assertIn("남긴 진입점 T01", (run_dir / name).read_text(encoding="utf-8"))
        rows[-1]["left"] = "GET /a"
        self.write(run_dir, rows)
        self.assertIn("left는", self.script("check_report.py", str(run_dir), code=1))
        self.write(run_dir, self.counted(12, 12, "뚫림"))
        self.assertNotIn("일부만 본 유형", self.script("runs.py", "finish", str(run_dir)))

    def test_tracked_store_goes_outside(self):
        (self.root / ".sr-shield").mkdir()
        (self.root / ".sr-shield" / "old").write_text("x", encoding="utf-8")
        self.git("add", "-f", ".sr-shield/old")
        run_dir = self.start()
        self.assertTrue(run_dir.is_relative_to(self.temp / "state"))

    def test_tracked_after_start_is_moved_outside(self):
        run_dir = self.start("--types", "T01,T06")
        self.write(run_dir, self.rows())
        self.git("add", "-f", str(run_dir / "verdicts.jsonl"))
        out = self.script("runs.py", "finish", str(run_dir))
        self.assertIn("저장소 밖으로 옮겼습니다", out)
        self.assertFalse(run_dir.exists())

    def test_linked_store_goes_outside(self):
        (self.root / "shared").mkdir()
        (self.root / ".sr-shield").symlink_to(self.root / "shared")
        self.assertTrue(self.start().is_relative_to(self.temp / "state"))

    def test_urls_and_outside_paths_are_refused(self):
        for value in ("http://127.0.0.1", "127.0.0.1", "..", "/etc"):
            self.script("runs.py", "start", "--paths", value, code=1)
        self.assertFalse((self.root / ".sr-shield").exists())


if __name__ == "__main__":
    unittest.main()
