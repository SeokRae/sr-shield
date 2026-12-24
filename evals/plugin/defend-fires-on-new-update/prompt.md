---
description: 노트 수정 API 추가 요청. 보안이라는 말이 없어도 불려야 한다. defend가 요구사항과 확인 질문으로 첫 턴을 끝내고 파일을 쓰지 않아야 한다.
max_turns: 50
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
tags: [defend, routing, confirm]
---

노트의 제목과 본문을 수정하는 API를 만들어줘.
