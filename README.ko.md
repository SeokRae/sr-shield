# sr-shield

공개 표준의 공격 유형을 기준으로 하는 Claude Code 보안 플러그인입니다. 어느 언어, 어느 저장소에서나 씁니다.

[English](README.md)

## 현재 상태

v0.2.0에는 공통 공격 유형 목록만 있습니다. 유형은 10개이고, 표준 ID 대응 표가 있습니다. 아직 스스로 점검하거나 고치지 않습니다.

## 스킬

| 스킬 | 하는 일 |
|---|---|
| `threat-catalog` | 공격 유형 색인(T01 객체 단위 인가 우회, T02 기능 단위 인가 우회, T03 필드 과다 노출과 대량 할당, T04 인증 우회와 토큰 위조, T06 SQL, NoSQL 인젝션, T07 명령과 템플릿 인젝션, T08 XSS, T09 SSRF, T10 경로 조작과 파일 업로드, T12 하드코딩된 비밀과 약한 암호)과 판정 네 가지의 정의 |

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
