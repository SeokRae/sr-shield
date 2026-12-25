#!/usr/bin/env python3
"""판정 결과 폴더를 만들고, 끝날 때 리포트를 만든다.

사용: python3 runs.py start [--types T01,T06] [--paths src,api]
      python3 runs.py finish <결과 폴더>

결과는 대상 저장소의 .sr-shield/runs/{시각}/에 둔다. git에 실릴 수 있으면 저장소 밖에 둔다.
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import check_report
import report

STORE = ".sr-shield"


def git(root, *args):
    command = ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "-C", str(root), *args]
    try:
        return subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None


def output(result):
    return result.stdout.strip() if result and result.returncode == 0 else None


def outside_base(root):
    state = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(state).resolve() / "sr-shield" / "runs" / root.name


def unsafe_before_write(root):
    """저장소 안에 쓰면 안 되는 이유. 없으면 None."""
    if output(git(root, "rev-parse", "--is-inside-work-tree")) != "true":
        return "git 저장소가 아니거나 git으로 확인할 수 없습니다"
    for path in (root / STORE, root / STORE / "runs", root / STORE / ".gitignore"):
        if path.is_symlink():
            return f"{path.relative_to(root)}가 링크입니다"
    tracked = output(git(root, "ls-files", "--", STORE))
    if tracked is None:
        return "git 추적 상태를 확인하지 못했습니다"
    if tracked:
        return f"{STORE} 안의 파일이 이미 git에 추적 중입니다"
    return None


def unsafe_after_write(root, run_dir):
    reason = unsafe_before_write(root)
    if reason:
        return reason
    ignored = git(root, "check-ignore", "-q", "--", str(run_dir / "verdicts.jsonl"))
    if ignored is None or ignored.returncode != 0:
        return "git이 결과 파일을 무시하지 않습니다"
    status = output(git(root, "status", "--porcelain", "--untracked-files=all", "--", STORE))
    if status is None:
        return "git status를 확인하지 못했습니다"
    if status:
        return "git status에 결과 파일이 나옵니다"
    return None


def new_dir(base):
    base.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    for suffix in ["", *(f"-{n}" for n in range(2, 100))]:
        path = base / (stamp + suffix)
        try:
            path.mkdir(mode=0o700)
            return path
        except FileExistsError:
            continue
    raise SystemExit("결과 폴더를 만들지 못했습니다")


def start(args):
    cwd = Path.cwd().resolve()
    top = output(git(cwd, "rev-parse", "--show-toplevel"))
    root = Path(top).resolve() if top else cwd
    names = report.type_names()
    types = [t.strip() for t in args.types.split(",") if t.strip()] if args.types else list(names)
    unknown = [t for t in types if t not in names]
    if unknown or not types:
        raise SystemExit(f"유형 색인에 없는 ID입니다: {', '.join(unknown)}")
    paths = []
    for value in (args.paths or "").split(",") if args.paths else ["."]:
        value = value.strip()
        target = (root / value).resolve()
        if not value or "://" in value or not target.exists() or not target.is_relative_to(root):
            raise SystemExit(f"저장소 안의 폴더나 파일만 대상입니다. URL, 호스트, IP는 받지 않습니다: {value!r}")
        paths.append(target.relative_to(root).as_posix())
    reason = unsafe_before_write(root)
    if reason is None:
        store = root / STORE
        store.mkdir(exist_ok=True)
        ignore = store / ".gitignore"
        if not ignore.is_file() or "*" not in ignore.read_text(encoding="utf-8", errors="replace").split():
            with ignore.open("a", encoding="utf-8") as f:
                f.write("\n*\n" if ignore.stat().st_size else "*\n")
        run_dir = new_dir(store / "runs")
        reason = unsafe_after_write(root, run_dir)
        if reason:
            run_dir.rmdir()
    if reason:
        run_dir = new_dir(outside_base(root))
    run = {
        "root": str(root),
        "name": root.name,
        "commit": output(git(root, "rev-parse", "--short", "HEAD")) or "",
        "started": datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %z"),
        "types": types,
        "paths": paths,
        "impact": True,
        "precondition": True,
        "entries": True,
    }
    (run_dir / "run.json").write_text(json.dumps(run, ensure_ascii=False) + "\n", encoding="utf-8")
    if reason:
        print(f"주의: 결과를 저장소 밖에 둡니다. 이유: {reason}")
    print(f"저장소: {root}")
    print(f"결과 폴더: {run_dir}")
    print(f"판정 파일: {run_dir / 'verdicts.jsonl'}")
    print(f"유형: {','.join(types)}")
    return 0


def finish(args):
    run_dir = Path(args.run_dir).resolve()
    run = report.load_run(run_dir)
    root = Path(run["root"]).resolve()
    if run_dir.is_relative_to(root):
        reason = unsafe_after_write(root, run_dir)
        if reason:
            target = new_dir(outside_base(root))
            target.rmdir()
            shutil.move(str(run_dir), str(target))
            run_dir = target
            print(f"주의: 결과를 저장소 밖으로 옮겼습니다. 이유: {reason}")
    print(f"결과 폴더: {run_dir}")
    if not (run_dir / "verdicts.jsonl").is_file():
        print("✖ verdicts.jsonl이 없습니다. 판정 파일을 쓰고 finish를 다시 실행합니다")
        return 1
    for name in ("report.md", "report.html"):
        (run_dir / name).unlink(missing_ok=True)
    errors = check_report.check(run_dir, rendered=False)
    if not errors:
        rows = [row for _, row in check_report.read_rows(run_dir)[0]]
        (run_dir / "report.md").write_bytes(report.render_md(run, rows).encode("utf-8"))
        (run_dir / "report.html").write_bytes(report.render_html(run, rows).encode("utf-8"))
        errors = check_report.check(run_dir)
    if errors:
        for error in errors:
            print(f"  - {error}")
        print(f"✖ 검사 실패 ({len(errors)}건). verdicts.jsonl을 고치고 finish를 다시 실행합니다")
        return 1
    s = report.summarize(run, rows)
    print("✔ 검사 통과")
    print("유형별 판정: " + ", ".join(f"{v} {s['counts'][v]}" for v in report.VERDICTS))
    print(f"뚫림 경로: {len(s['broken'])}건")
    if s["broken"]:
        print(report.count_line(s))
        print("\n".join(report.reply_table(s)))
    if s["partial"]:
        print(report.partial_line(s))
        print("\n".join(report.left_lines(s)))
    print(report.review_line(s))
    print(f"리포트: {run_dir / 'report.html'}")
    print(f"리포트(마크다운): {run_dir / 'report.md'}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("start")
    one.add_argument("--types")
    one.add_argument("--paths")
    one.set_defaults(run=start)
    two = commands.add_parser("finish")
    two.add_argument("run_dir")
    two.set_defaults(run=finish)
    args = parser.parse_args()
    try:
        return args.run(args)
    except (OSError, ValueError, KeyError) as e:
        print(f"✖ 실패: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
