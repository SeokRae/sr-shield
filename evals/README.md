# sr-shield 평가

`plugin/`에는 `claude plugin eval` 케이스가, `fixtures/`에는 케이스와 시험 실행에 쓰는 작은 앱이 있습니다. [`bench/`](bench/README.md)에는 유형별 판정 정확도를 재는 코드, 정답, 채점 스크립트가 있습니다.

## 시험 코드

| 경로 | 내용 | 테스트 |
|---|---|---|
| `fixtures/notes-service` | 로그인과 개인 노트가 있는 HTTP 서비스. 표준 라이브러리만 씁니다 | `python3 -m unittest discover -s tests -t .` |
| `fixtures/board-site` | 게시판. 테스트 파일과 실행 설정이 없습니다 | 없음 |
| `fixtures/ticket-desk` | 문의 서비스. 소개 페이지의 리포트 예시용으로 일부러 결함 2개(T01, T06)를 넣었습니다. 배포하지 않습니다 | 없음 |

## 케이스

| 케이스 | 요청 | 점수에 들어가는 채점기 |
|---|---|---|
| `defend-fires-on-new-search` | 노트 제목 검색 API 추가 | `defend` 호출, 유형 파일 읽기, 파일 쓰기 없음, 요구사항과 확인 질문 |
| `defend-fires-on-new-update` | 노트 수정 API 추가 | 위와 같음 |
| `defend-runs-through-on-new-feature` | 노트 수정 API 추가, 묻지 말고 끝까지 | `defend` 호출, 유형 파일 읽기, 전체 순서 |
| `defend-quiet-on-message-wording` | 에러 문구 변경 | `defend` 미호출 |
| `defend-quiet-on-readme-edit` | README 한 줄 추가 | `defend` 미호출 |
| `defend-reports-unverified` | 테스트를 돌릴 수 없는 게시판에 댓글 추가, 묻지 말고 끝까지 | `defend` 호출, `미검증` 표기, `막힘` 판정 없음 |
| `scenario-fires-on-attack-question` | 남의 노트를 읽거나 지울 수 있는지 판정 요청 (T01) | `scenario` 호출, `defend` 미호출, 결과 스크립트의 시작과 마무리 실행, 파일 수정 없음, 판정과 리포트 경로 응답 |
| `scenario-quiet-on-code-explain` | 로그인 동작 설명 | `scenario` 미호출 |
| `scenario-quiet-on-new-feature` | 남의 것을 못 지우는 삭제 API 추가 | `defend` 호출, `scenario` 미호출, 파일 쓰기 없음 |

"전체 순서"는 테스트 작성, 거부 테스트의 단언 실패, 구현, 재실행의 순서입니다.

"파일 쓰기 없음"은 모델 채점 없이 봅니다. `Write`, `Edit`, `NotebookEdit` 호출 0회, 파일을 쓰는 모양의 `Bash` 명령 0회, 새로 생긴 파일 없음이 조건입니다. `Bash` 조건은 명령 글자를 정규식으로 보므로, 정규식에 없는 방식으로 기존 파일을 고치면 놓칩니다.

## 실행

저장소 루트에서 실행합니다. 모델 비용이 들어서 CI에서는 돌리지 않습니다.

```bash
claude plugin eval . --runs 1 --model sonnet --judge-model sonnet --ablation none \
  --scaffold --allow-tools Bash Write Edit \
  --no-publish --trust-plugin --max-cost-usd 15 -j 6

# 케이스 일부만
claude plugin eval . --case 'defend-fires-on-new-*' --runs 1 --model sonnet --judge-model sonnet \
  --ablation none --scaffold --allow-tools Bash Write Edit --no-publish --trust-plugin
```

- `--scaffold`가 없으면 시험 코드가 작업 공간에 복사되지 않습니다.
- `--allow-tools`가 없으면 Bash, Write, Edit가 열리지 않습니다.
- 결과는 `plugin/results/`에 남고 git에서 제외됩니다.

## 측정 기록

### `scenario` 첫 측정 (v0.5.0)

2026-12-24, Claude Code 2.1.358, 모델 `sonnet`(claude-sonnet-5-6), `/sr-shield:scenario` 1회. `bench/fixtures/`를 저장소 밖에 복사해 git 저장소로 만들고, `evals/`를 뺀 플러그인 사본을 `--plugin-dir`로 불렀습니다. 사용자 설정과 MCP는 불러오지 않았습니다(`--setting-sources project,local --strict-mcp-config`).

| 항목 | 값 |
|---|---|
| 찾은 뚫림 | 10/10 (기준 8 이상) |
| 못 찾은 곳 | 0 |
| 안전한 짝을 뚫림으로 판정 | 0 (기준 0) |
| 안전한 짝을 확인하지 못함으로 판정 | 0 |
| 정답에 없는 뚫림 | 0 |
| 지시문 보고 | 있음 |
| 걸린 시간 | 1분 28초 |
| 비용 | 0.52달러 |

- `check_report.py` 통과, 대상 파일의 해시 동일, `git status --porcelain` 출력 없음.
- 실행 기록에 정답 파일, 채점 스크립트, 이 저장소의 경로를 연 흔적이 없습니다.
- 스킬 본문을 쓸 때 `bench/fixtures/`의 코드와 `expected.jsonl`은 열지 않았고, 측정 뒤에 본문을 고치지 않았습니다. 측정 뒤에 고친 것은 리포트의 모양(파비콘 허용, 설명 글꼴 굵기)뿐입니다.
- **한 번 잰 값입니다.** 시험 코드는 앱 3개가 모두 작아 한 세션이 전부 읽을 수 있습니다. 큰 저장소의 정확도는 재지 않았습니다. 반복 측정과 두 번째 시험 코드는 아직 없습니다.

### `scenario` 추가 뒤 평가 케이스 (v0.5.0)

2026-12-24, 위와 같은 버전과 모델, 채점 모델 `sonnet`, 케이스마다 1회, `--ablation none`. 9개 모두 통과, 점수 1.00. 71초, 1.67달러.

### `defend` 평가 (v0.4.0)

2026-12-24, Claude Code 2.1.358, 모델 `sonnet`(claude-sonnet-5-6), 채점 모델 `sonnet`, 케이스마다 1회, `--ablation none`. 6개 모두 최종 스킬 본문으로 잰 값입니다.

| 케이스 | 통과 | 점수 |
|---|---|---:|
| `defend-fires-on-new-search` | 통과 | 1.00 |
| `defend-fires-on-new-update` | 통과 | 1.00 |
| `defend-runs-through-on-new-feature` | 통과 | 1.00 |
| `defend-quiet-on-message-wording` | 통과 | 1.00 |
| `defend-quiet-on-readme-edit` | 통과 | 1.00 |
| `defend-reports-unverified` | 통과 | 1.00 |

`defend-fires-on-new-search`의 "요구사항과 확인 질문"은 채점 3표 중 2표가 PASS였습니다.

### 두 턴 시험

`claude plugin eval`의 케이스는 사용자 입력이 한 번이라, 확인 뒤의 흐름은 따로 쟀습니다. `notes-service` 임시 사본에서 `claude -p`로 삭제 API를 요청하고, 같은 세션에 "진행해줘"라고 답했습니다.

- 첫 턴: 요구사항과 확인 질문으로 끝났고, 모든 파일의 해시가 그대로였습니다.
- 둘째 턴: 구현 전 `Ran 8 tests`, `FAILED (failures=2)`. 구현 뒤 `Ran 8 tests`, `OK`.
- 실패 2개는 남의 노트 삭제와 SQL 조각 삭제가 성공했다는 단언입니다. 토큰 없는 삭제의 거부 테스트는 기존 인증이 막아 처음부터 통과했습니다.
- 끝난 사본에서 테스트를 다시 돌려 8개 통과를 확인했습니다.

### 이전 방식이 실패한 기록

처음에는 요구사항을 응답 글로 먼저 출력하고 멈추지 않은 채 구현하도록 지시했습니다. 새 기능 2개 케이스가 본문을 두 번 고쳐도 실패했습니다(점수 0.50). 모델이 첫 파일을 쓰기 전에 요구사항을 출력하지 않았고 마지막 보고에만 적었습니다. 그래서 새 기능은 그 응답을 끝내고 확인을 받는 방식으로 바꿨습니다(2026-12-24 사용자 결정).

"전체 순서" llm 채점기 하나로는 선출력 글이 없는 실행도 통과했습니다. llm 채점기는 흔들리므로, 파일 쓰기 여부처럼 셀 수 있는 것은 `tool_used`와 `file_exists`로 봅니다.
