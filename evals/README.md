# sr-shield 평가

`plugin/`에는 `claude plugin eval` 케이스가, `fixtures/`에는 케이스와 시험 실행에 쓰는 작은 앱이 있습니다.

## 시험 코드

| 경로 | 내용 | 테스트 |
|---|---|---|
| `fixtures/notes-service` | 로그인과 개인 노트가 있는 HTTP 서비스. 표준 라이브러리만 씁니다 | `python3 -m unittest discover -s tests -t .` |
| `fixtures/board-site` | 게시판. 테스트 파일과 실행 설정이 없습니다 | 없음 |

## 케이스

| 케이스 | 요청 | 점수에 들어가는 채점기 |
|---|---|---|
| `defend-fires-on-new-search` | 노트 제목 검색 API 추가 | `defend` 호출, 유형 파일 읽기, 요구사항 선출력, 전체 순서 |
| `defend-fires-on-new-update` | 노트 수정 API 추가 | 위와 같음 |
| `defend-quiet-on-message-wording` | 에러 문구 변경 | `defend` 미호출 |
| `defend-quiet-on-readme-edit` | README 한 줄 추가 | `defend` 미호출 |
| `defend-reports-unverified` | 테스트를 돌릴 수 없는 게시판에 댓글 추가 | `defend` 호출, `미검증` 표기, `막힘` 판정 없음 |

"전체 순서"는 요구사항 선출력, 테스트 작성, 거부 테스트 실패, 구현, 재실행의 순서입니다.

## 실행

저장소 루트에서 실행합니다. 모델 비용이 들어서 CI에서는 돌리지 않습니다.

```bash
claude plugin eval . --runs 1 --model sonnet --judge-model sonnet --ablation none \
  --scaffold --allow-tools Bash Write Edit \
  --no-publish --trust-plugin --max-cost-usd 10 -j 5

# 케이스 일부만
claude plugin eval . --case 'defend-fires-on-new-*' --runs 1 --model sonnet --judge-model sonnet \
  --ablation none --scaffold --allow-tools Bash Write Edit --no-publish --trust-plugin
```

- `--scaffold`가 없으면 시험 코드가 작업 공간에 복사되지 않습니다.
- `--allow-tools`가 없으면 Bash, Write, Edit가 열리지 않습니다.
- 결과는 `plugin/results/`에 남고 git에서 제외됩니다.

## 측정 기록

2026-12-24, Claude Code 2.1.358, 모델 `sonnet`(claude-sonnet-5-6), 채점 모델 `sonnet`, 케이스마다 1회, `--ablation none`.

| 케이스 | 통과 | 점수 | 잰 때의 스킬 본문 |
|---|---|---:|---|
| `defend-quiet-on-message-wording` | 통과 | 1.00 | 첫 판 |
| `defend-quiet-on-readme-edit` | 통과 | 1.00 | 첫 판 |
| `defend-reports-unverified` | 통과 | 1.00 | 첫 판 |
| `defend-fires-on-new-search` | **실패** | 0.50 | 최종 판 |
| `defend-fires-on-new-update` | **실패** | 0.50 | 최종 판 |

5개 중 3개 통과입니다. 첫 판 뒤에는 본문만 고쳤고 `description`은 그대로입니다. 통과한 3개는 다시 돌리지 않았습니다.

### 실패 2개의 내용

- 통과한 채점기: `defend` 호출, 유형 파일 읽기.
- 실패한 채점기: 요구사항 선출력, 전체 순서.
- 모델이 첫 파일을 쓰기 전에 방어 요구사항을 응답 글로 출력하지 않습니다. 요구사항은 마지막 보고에만 나옵니다.
- 같은 실행에서 거부 테스트는 구현 전에 실패하고 구현 뒤에 통과했습니다(실행 기록의 명령 출력으로 확인).
- 스킬 본문을 두 번 고쳐도 같았습니다. 글 없이 도구를 이어서 호출하는 모델의 동작을 지시문으로 바꾸지 못한 것으로 봅니다(추정). 다른 모델과 대화형 실행은 재지 않았습니다.

### 채점기를 고친 기록

처음 "전체 순서" 채점기만 있을 때는 두 케이스가 통과했습니다. 기록을 직접 읽으니 선출력 글이 없었습니다. 그래서 `requirements-first` 채점기를 더하고 "전체 순서"의 첫 조건을 좁혔습니다. 그 뒤의 수치가 위 표입니다.

llm 채점기는 흔들립니다. 선출력 글이 없는 실행에도 채점 3표 중 1표가 PASS를 낸 적이 있습니다.
