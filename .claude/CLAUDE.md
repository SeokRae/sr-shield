# sr-shield

공개 표준의 공격 유형 목록 하나를 함께 쓰는 Claude Code 보안 플러그인.

## 구조

```
.claude/CLAUDE.md                       # 이 파일. 루트에 두면 claude plugin validate --strict 가 실패한다
.claude-plugin/{plugin.json, marketplace.json}
.githooks/commit-msg
.github/workflows/validate.yml
.github/workflows/pages.yml             # main에 push하면 docs/를 GitHub Pages로 배포
scripts/validate-structure.py
scripts/build_page.py                   # 소개 페이지의 생성 구역을 채운다
scripts/test_scenario.py                # scenario의 결과 스크립트 시험 (모델 없음)
docs/index.html                         # 소개 페이지
docs/example-report.html                # scenario가 evals/fixtures로 만든 리포트 예시
docs/sources.md                         # 표준 ID, 확인한 주소, 확인일
skills/threat-catalog/
  SKILL.md                              # 유형 색인, 판정 정의
  references/types/T{NN}-{name}.md      # 유형 파일
skills/defend/SKILL.md                  # 개발 도움 스킬
skills/scenario/SKILL.md                # 시나리오 판정 스킬
skills/scenario/scripts/                # 결과 폴더, 리포트 생성, 검사
evals/
  README.md                             # 평가 실행 방법과 측정 기록
  fixtures/                             # 평가와 시험 실행에 쓰는 작은 앱
  plugin/                               # claude plugin eval 케이스
  bench/                                # 판정 정확도 시험: 앱, 정답(expected.jsonl), score.py
```

## 저장소 규칙

- 이 저장소는 공개입니다. 실제 프로젝트의 취약점 점검 결과를 넣지 않습니다.
- 독립 실행형 공격 스크립트와 페이로드 모음을 넣지 않습니다.
- 표준 문서의 본문을 옮기거나 번역하지 않습니다. ID, 항목 이름, 링크만 적고 요지는 새로 씁니다.
- 표준 ID는 공식 페이지에서 확인한 것만 적고, `docs/sources.md`에 주소와 날짜를 남깁니다.

## 유형 파일

- 개념만 적습니다. 특정 언어나 프레임워크의 API 이름과 설정 키는 적지 않습니다.
- 필수 절: 공격 요지, 적용 신호, 진입점, 피해 지점, 추적 질문, 막힘으로 인정하는 근거, 흔한 오판, 방어 요건, 방어 테스트 형태
- 새 유형은 `SKILL.md`의 유형 색인 표, `references/standards-map.md`, `references/coverage.md`에도 추가합니다.
- 다른 유형과 겹치는 곳의 경계는 두 파일의 공격 요지에 적습니다. 값의 흐름이 아닌 것을 보는 유형은 진입점 절에 뚫림 조건을 적습니다.

## 소개 페이지

- `docs/index.html`의 `<!-- gen:이름 -->` 구역은 손으로 고치지 않습니다. 유형 카드는 유형 파일과 유형 색인, 판정 설명은 `threat-catalog/SKILL.md`, 표준 항목별 표는 `references/coverage.md`, 버전은 `plugin.json`에서 만듭니다.
- 원본이나 버전을 바꾸면 `python3 scripts/build_page.py`를 실행해 함께 커밋합니다. 어긋나면 `validate-structure.py`가 실패합니다.
- 새 유형은 `build_page.py`의 `GROUPS`에도 추가합니다.
- 생성 구역 밖의 글(공격 경로 그림, 개발 순서 예시, 설치 명령)은 스킬의 동작이 바뀌면 손으로 고칩니다.
- 외부 글꼴, 외부 스크립트, 방문 추적 코드를 넣지 않습니다.

## 버전과 PR

- 스킬을 고친 PR은 같은 PR에서 버전을 올립니다.
- 버전은 세 곳을 같은 값으로 둡니다: `plugin.json`의 `version`, `marketplace.json`의 `metadata.version`과 `plugins[0].version`
- 스킬을 추가하면 `plugin.json`의 `skills` 배열, `README.md`와 `README.ko.md`의 스킬 표에도 추가합니다.

| 변경 | 올릴 자리 |
|---|---|
| 스킬 추가, 기능 확장 | MINOR |
| 버그 수정, 문서 수정 | PATCH |
| 스킬 제거, 인터페이스 변경 | MAJOR (1.0.0 전에는 MINOR) |

## 작업 흐름

이슈 → `feature/{번호}-{설명}` → 커밋 `feat|fix|chore|docs: ... (#번호)` → PR(`Closes #번호`)

머지 방식은 `--merge`(머지 커밋)입니다.

## 머지 전 검증

```bash
python3 scripts/validate-structure.py
python3 evals/bench/score.py --self-test
python3 scripts/test_scenario.py
claude plugin validate --strict .
claude --plugin-dir .   # 스킬 목록에 sr-shield 스킬이 나오는지 확인
```

`docs/index.html`을 고친 PR은 로컬 서버로 페이지를 열어 확인합니다. 폭 375px과 1280px, 밝은 화면과 어두운 화면, 키보드 조작, 콘솔 오류를 봅니다.

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

스킬의 `description`이나 본문을 고친 PR은 `evals/README.md`의 명령으로 평가 케이스도 돌립니다. 모델 비용이 들어 CI에는 넣지 않습니다.

PR의 CI(`validate.yml`)가 통과해야 합니다.

## 릴리즈 (PR 머지 후)

```bash
git checkout main && git pull origin main
python3 scripts/validate-structure.py   # 실패하면 태그를 만들지 않는다
git tag -a v{version} -m "v{version}: {요약}"
git push origin v{version}
gh release create v{version} --title "v{version}" --generate-notes
```

## Git 훅

클론 후 한 번 켭니다.

```bash
git config core.hooksPath .githooks
```
