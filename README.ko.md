# sr-shield

공개 표준의 공격 유형을 기준으로 하는 Claude Code 보안 플러그인입니다. 어느 언어, 어느 저장소에서나 씁니다.

[English](README.md) | [소개 페이지](https://seokrae.github.io/sr-shield/)

## 현재 상태

v0.6.0에는 공통 공격 유형 목록(21개, 표준 ID 대응 표, [표준 항목 20개별 다루는 범위](skills/threat-catalog/references/coverage.md)), 개발 도움 스킬 `defend`, 시나리오 판정 스킬 `scenario`가 있습니다. 저장소 전체 지도를 만들어 병렬로 점검하는 기능은 아직 없습니다.

## 스킬

| 스킬 | 하는 일 |
|---|---|
| `defend` | 기능을 만들거나 고칠 때 해당하는 공격 유형을 골라 방어 요구사항을 정하고(새 기능이면 확인을 받음), 거부 테스트를 먼저 쓴 뒤 구현하고, 바꾼 경로를 판정 |
| `scenario` | 지금 있는 코드를 공격 유형별로 진입점에서 피해 지점까지 추적해 판정하고, 결과를 `.sr-shield/runs/{시각}/`의 `verdicts.jsonl`, `report.md`, `report.html`로 남김. 대상 코드는 고치지 않음 |
| `threat-catalog` | 공격 유형 색인(T01 객체 단위 인가 우회, T02 기능 단위 인가 우회, T03 필드 과다 노출과 대량 할당, T04 인증 우회와 토큰 위조, T05 자격증명 대입과 세션 고정, T06 SQL, NoSQL 인젝션, T07 명령과 템플릿 인젝션, T08 XSS, T09 SSRF, T10 경로 조작과 파일 업로드, T11 역직렬화와 XXE, T12 하드코딩된 비밀과 약한 암호, T13 설정 오류와 노출, T14 공급망, T15 CSRF, T16 자원 고갈과 업무 흐름 남용, T17 예외 처리 실패, T18 로그 누락과 로그 인젝션, T19 방치된 API, T20 외부 API 응답을 그대로 믿음, T21 동시 요청으로 중복 처리)과 판정 네 가지의 정의 |

## `defend` 켜는 방법

1. 직접 부르기: `/sr-shield:defend 노트에 첨부 파일 기능을 추가해줘`
2. 자동 호출: 외부 입력, 인증, 권한, 파일, 외부 요청, 비밀값을 다루는 기능을 요청하면 스킬 설명을 보고 모델이 부릅니다. 모델이 정하므로 매번 불린다는 보장은 없습니다.
3. 프로젝트 선언: 프로젝트의 `CLAUDE.md`에 아래 한 줄을 그대로 붙여 넣습니다.

```markdown
외부 입력, 인증, 권한, 파일, 외부 요청, 비밀값을 다루는 코드를 만들거나 고칠 때는, 코드를 쓰기 전에 `sr-shield:defend` 스킬을 부른다.
```

새 기능을 요청하면 `defend`는 방어 요구사항과 고르지 않은 유형을 보여 주고, 진행할지 묻고, 파일을 쓰지 않은 채 그 응답을 끝냅니다. 진행하라고 답하거나 요구사항을 고쳐 주면 이어서 만듭니다.

취약점 수정 요청과 "끝까지 알아서 해줘"처럼 멈추지 말라고 한 요청은 멈추지 않습니다. **이 두 경우에는 요구사항이 마지막 보고에만 나올 수 있습니다.** 코드를 다 쓴 뒤입니다.

이 동작은 sonnet 헤드리스 실행에서 케이스마다 1회 잰 것입니다([측정 기록](evals/README.md)).

`defend`의 판정은 코드를 쓴 세션이 스스로 한 것이라 독립 검증이 없습니다. 테스트를 돌릴 수 없으면 `미검증`으로 보고합니다.

## `scenario` 쓰기

```text
/sr-shield:scenario
/sr-shield:scenario T01과 T06만 api 폴더에서
```

"남의 데이터를 읽을 수 있는지 확인해줘"처럼 물어도 스킬 설명을 보고 모델이 부릅니다. 매번 불린다는 보장은 없습니다.

- `python3`와 셸 실행 허용이 필요합니다. 리포트 두 개는 스크립트가 `verdicts.jsonl`에서 만듭니다.
- 결과 폴더는 `.sr-shield/.gitignore`로 git에서 빠집니다. git 저장소가 아니거나, `.sr-shield/`가 이미 추적 중이거나, 확인에 실패하면 `~/.local/state/sr-shield/runs/`에 둡니다.
- 리포트에는 취약점의 위치와 경로가 적힙니다. 공유에 주의하세요.
- 판정은 추적한 세션이 스스로 한 것이라 **독립 검증이 없습니다**.
- 예시: [실제 실행으로 만든 HTML 리포트](https://seokrae.github.io/sr-shield/example-report.html)

## 설치

```bash
claude plugin marketplace add SeokRae/sr-shield
claude plugin install sr-shield@sr-shield
```

외부 마켓플레이스의 자동 갱신은 기본으로 꺼져 있습니다. 갱신 명령은 아래와 같습니다.

```bash
claude plugin marketplace update sr-shield
claude plugin update sr-shield@sr-shield
```

## 범위

- 소스 코드를 읽습니다. `scenario`는 결과 폴더만 쓰고 대상 코드를 고치지 않습니다. `defend`는 요청받은 코드와 테스트를 대상 저장소 안에 쓰고, 테스트를 로컬에서 돌립니다. 외부 서버로 공격 요청을 보내지 않습니다.
- 독립 실행형 공격 스크립트와 페이로드 모음을 넣지 않습니다.

## 라이선스

[MIT](LICENSE). 표준 인용은 [NOTICE.md](NOTICE.md)를 봅니다.
