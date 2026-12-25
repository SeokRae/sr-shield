# sr-shield

A Claude Code security plugin built on attack types from public standards. It works with any language and any repository.

[한국어](README.ko.md) | [Intro page (Korean)](https://seokrae.github.io/sr-shield/)

## Status

v0.9.0 ships the shared threat catalog (21 attack types, a map to standard IDs, and [what each of the 20 standard items covers](skills/threat-catalog/references/coverage.md), in Korean), the `defend` development skill and the `scenario` verdict skill. `scenario` can trace types in parallel and independently challenge `뚫림` candidates, only when you ask for it. It does not yet map a whole repository.

## Skills

| Skill | What it does |
|---|---|
| `defend` | While you build or fix a feature: picks the matching attack types and lists defense requirements, asks before building a new feature, writes rejection tests first, implements, then gives a verdict on the changed paths |
| `scenario` | Traces existing code per attack type from entry point to impact, gives a verdict per path, and writes `verdicts.jsonl`, `report.md` and `report.html` under `.sr-shield/runs/{time}/`. It does not edit the target code |
| `threat-catalog` | Attack type index (T01 object level authorization, T02 function level authorization, T03 excessive data exposure and mass assignment, T04 authentication bypass and token forgery, T05 credential stuffing and session fixation, T06 SQL and NoSQL injection, T07 command and template injection, T08 XSS, T09 SSRF, T10 path traversal and file upload, T11 insecure deserialization and XXE, T12 hardcoded secrets and weak cryptography, T13 misconfiguration and exposure, T14 supply chain, T15 CSRF, T16 resource exhaustion and business flow abuse, T17 mishandled exceptions, T18 missing logs and log injection, T19 forgotten APIs, T20 unsafe consumption of external APIs, T21 duplicate processing by concurrent requests) and the four verdict definitions |

## Turning on `defend`

1. Call it: `/sr-shield:defend add attachments to notes`
2. Automatic: when you ask for code that handles outside input, authentication, permissions, files, outbound requests, or secrets, the model can call it from the skill description. The model decides, so a call is not guaranteed.
3. Declare it: paste this line into your project's `CLAUDE.md`.

```markdown
외부 입력, 인증, 권한, 파일, 외부 요청, 비밀값을 다루는 코드를 만들거나 고칠 때는, 코드를 쓰기 전에 `sr-shield:defend` 스킬을 부른다.
```

For a new feature, `defend` shows the defense requirements and the attack types it left out, asks whether to proceed, and ends the turn without writing any file. Reply to proceed, or correct the requirements first.

It does not stop for a vulnerability fix, or when you tell it not to (for example "끝까지 알아서 해줘"). **In those two cases the requirements may appear only in the final report**, after the code is written.

This was measured with sonnet in headless runs, once per case ([measurements](evals/README.md)).

The skill text and its reports are in Korean. The verdict comes from the same session that wrote the code, so there is no independent review. If tests cannot run, the report says `미검증` (not verified).

## Using `scenario`

```text
/sr-shield:scenario
/sr-shield:scenario only T01 and T06, in the api folder
```

The model can also call it when you ask whether existing code can be attacked. A call is not guaranteed.

- Needs `python3` and permission to run shell commands. A script builds both reports from `verdicts.jsonl`.
- `.sr-shield/.gitignore` keeps results out of git. If the target is not a git repository, `.sr-shield/` is already tracked, or the check fails, results go to `~/.local/state/sr-shield/runs/`.
- **Preconditions and entry counts:** each `뚫림` path states the stored state, query condition or setting the damage needs. Each type states how many entry points were traced out of how many, and a type that was not fully traced cannot be `막힘` (blocked). The model writes both values; the check script only catches missing or inconsistent ones.
- **Ordered by impact:** each `뚫림` (vulnerable) path gets an impact (`높음` high, `정하지 못함` undetermined, `중간` medium, `낮음` low) with a one-line reason. The report and the final reply list the largest first. The report folds the low ones and shows their count. Impact is the model's judgment and can be wrong; no CVSS-like score is made up.
- A report lists where the code is vulnerable. Share it with care.
- By default one session traces the types one by one. It starts no agents and asks nothing about how to run. There is **no independent review** of its verdicts.
- Example: [an HTML report from a real run](https://seokrae.github.io/sr-shield/example-report.html)

### Optional: parallel tracing and independent review

Each is turned on only when your request says so. The skill then says that agents and cost go up and asks once; if you also say not to ask for confirmation, it starts right away.

```text
/sr-shield:scenario with parallel tracing
/sr-shield:scenario with independent review
```

"Be thorough" or "do not ask, just go" alone turns nothing on.

- **Parallel tracing:** up to four read-only `path-tracer` agents trace groups of types. Types whose agent does not answer stay `확인하지 못함` (not confirmed).
- **Independent review:** a read-only `verdict-verifier` agent gets only the location, type and claim of each `뚫림` (vulnerable) candidate and tries to refute it. A refutation needs the blocking `file:line`, and refuted claims stay in the report. `막힘` (blocked) verdicts are not reviewed.
- **It costs more, and the benefit is not shown.** One run with both on, on the largest test apps, took $5.72 and 14m28s (v0.6.0: $1.19 to $1.92). The review removed no finding in that run ([measurements](evals/README.md)).

## Install

```bash
claude plugin marketplace add SeokRae/sr-shield
claude plugin install sr-shield@sr-shield
```

Auto-update is off by default for third-party marketplaces. To update:

```bash
claude plugin marketplace update sr-shield
claude plugin update sr-shield@sr-shield
```

## Scope

- Reads source code. `scenario` writes only its result folder. `defend` writes the code and tests you ask for inside the target repository and runs the tests locally. It does not send attack requests to external servers.
- No standalone attack scripts or payload collections.

## License

[MIT](LICENSE). Standard references: [NOTICE.md](NOTICE.md).
