#!/usr/bin/env python3
"""scenario 스킬의 결과 스크립트를 모델 없이 시험한다.

사용: python3 scripts/test_scenario.py
"""
import json
import os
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
        }
        row.update(change)
        row.setdefault("evidence", {v: self.line(v) for v in row["locations"]})
        directive = {"directive": "conf.py:1", "evidence": {"conf.py:1": "SECRET_KEY ="}}
        return [row, {"type": "T06", "verdict": "해당 없음", "note": HOSTILE_TEXT}, directive]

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
