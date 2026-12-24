# 표준 항목별 다루는 범위

OWASP Top 10 2025와 API Security Top 10 2023의 20개 항목마다 다루는 유형과 다루지 않는 범위를 적습니다. 다루는 유형은 [standards-map.md](standards-map.md)와 같아야 하고, 구조 검사가 확인합니다. 다루는 유형이 있어도 그 항목의 모든 약점을 점검한다는 뜻은 아닙니다.

| 항목 | 이름 | 다루는 유형 | 다루지 않는 범위 |
|---|---|---|---|
| A01:2025 | Broken Access Control | T01, T02, T03, T09, T10, T15 | 저장소 밖에서 정하는 접근 정책(클라우드 권한, 앞단 장비의 경로 차단) |
| A02:2025 | Security Misconfiguration | T11, T13 | 운영 서버, 클라우드, 앞단 장비의 실제 설정 값. 저장소에 없으면 확인하지 못함 |
| A03:2025 | Software Supply Chain Failures | T14 | 알려진 취약 버전 조회, 관리가 끊긴 구성 요소 판별, 빌드 시스템의 접근 권한 |
| A04:2025 | Cryptographic Failures | T12 | 전송 구간의 통신 규약과 인증서 설정, 키 교체와 보관 절차 |
| A05:2025 | Injection | T06, T07, T08 | 디렉터리 질의, 메일 헤더, 문서 수식처럼 색인에 없는 해석기로 가는 입력 |
| A06:2025 | Insecure Design | T10, T16, T21 | 설계 단계의 위협 분석과 요구사항 누락 전반. 코드에서 확인되는 업무 규칙만 봅니다 |
| A07:2025 | Authentication Failures | T04, T05, T12 | 다중 인증 도입 여부, 비밀번호 작성 규칙, 외부 인증 제공자의 설정 |
| A08:2025 | Software or Data Integrity Failures | T03, T11, T14 | 배포 절차의 접근 권한, 저장한 데이터의 변조 탐지 |
| A09:2025 | Security Logging and Alerting Failures | T18 | 경보 규칙, 탐지와 대응 절차, 기록 보관 기간 |
| A10:2025 | Mishandling of Exceptional Conditions | T17 | 메모리 관리 오류처럼 언어 실행 환경 수준의 결함 |
| API1:2023 | Broken Object Level Authorization | T01 | 저장소 밖의 정책 서버가 정하는 객체 권한 |
| API2:2023 | Broken Authentication | T04, T05 | 다중 인증, 외부 인증 제공자의 설정 |
| API3:2023 | Broken Object Property Level Authorization | T03 | 실행 중 응답에만 나타나는 필드. 코드에서 보이는 필드만 봅니다 |
| API4:2023 | Unrestricted Resource Consumption | T16 | 네트워크 계층의 서비스 거부, 앞단 장비의 호출 빈도와 본문 크기 한도 |
| API5:2023 | Broken Function Level Authorization | T02 | 앞단 장비가 정하는 경로별 접근 정책 |
| API6:2023 | Unrestricted Access to Sensitive Business Flows | T16 | 사람과 자동화 프로그램을 가려내는 탐지 |
| API7:2023 | Server Side Request Forgery | T09 | 방화벽처럼 저장소 밖의 네트워크 차단 규칙 |
| API8:2023 | Security Misconfiguration | T13 | 실제 배포 환경의 설정, 보안 갱신 적용 여부 |
| API9:2023 | Improper Inventory Management | T19 | 저장소 밖의 호스트와 배포돼 남은 옛 서버, 공개 문서 목록의 관리 |
| API10:2023 | Unsafe Consumption of APIs | T20 | 외부 서비스 자체의 보안 수준 |
