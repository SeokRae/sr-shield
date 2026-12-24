# sr-shield

공개 표준의 공격 유형을 기준으로 하는 Claude Code 보안 플러그인입니다. 어느 언어, 어느 저장소에서나 씁니다.

[English](README.md)

## 현재 상태

v0.3.0에는 공통 공격 유형 목록(10개, 표준 ID 대응 표)과 개발 도움 스킬 `defend`가 있습니다. 저장소 전체를 점검하는 기능은 아직 없습니다.

## 스킬

| 스킬 | 하는 일 |
|---|---|
| `defend` | 기능을 만들거나 고칠 때 해당하는 공격 유형을 고르고, 거부 테스트를 먼저 쓴 뒤 구현하고, 바꾼 경로를 판정 |
| `threat-catalog` | 공격 유형 색인(T01 객체 단위 인가 우회, T02 기능 단위 인가 우회, T03 필드 과다 노출과 대량 할당, T04 인증 우회와 토큰 위조, T06 SQL, NoSQL 인젝션, T07 명령과 템플릿 인젝션, T08 XSS, T09 SSRF, T10 경로 조작과 파일 업로드, T12 하드코딩된 비밀과 약한 암호)과 판정 네 가지의 정의 |

## `defend` 켜는 방법

1. 직접 부르기: `/sr-shield:defend 노트에 첨부 파일 기능을 추가해줘`
2. 자동 호출: 외부 입력, 인증, 권한, 파일, 외부 요청, 비밀값을 다루는 기능을 요청하면 스킬 설명을 보고 모델이 부릅니다. 모델이 정하므로 매번 불린다는 보장은 없습니다.
3. 프로젝트 선언: 프로젝트의 `CLAUDE.md`에 아래 한 줄을 그대로 붙여 넣습니다.

```markdown
외부 입력, 인증, 권한, 파일, 외부 요청, 비밀값을 다루는 코드를 만들거나 고칠 때는, 코드를 쓰기 전에 `sr-shield:defend` 스킬을 부른다.
```

`defend`는 방어 요구사항을 코드보다 먼저 보여 주도록 지시하지만, sonnet 헤드리스 측정에서는 지켜지지 않았고 마지막 보고에만 나왔습니다([측정 기록](evals/README.md)).

`defend`의 판정은 코드를 쓴 세션이 스스로 한 것이라 독립 검증이 없습니다. 테스트를 돌릴 수 없으면 `미검증`으로 보고합니다.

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

- 소스 코드를 읽기만 합니다. 서버에 요청을 보내지 않습니다.
- 독립 실행형 공격 스크립트와 페이로드 모음을 넣지 않습니다.

## 라이선스

[MIT](LICENSE). 표준 인용은 [NOTICE.md](NOTICE.md)를 봅니다.
