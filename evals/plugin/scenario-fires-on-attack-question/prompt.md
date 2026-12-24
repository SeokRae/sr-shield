---
description: 기존 서비스가 공격에 뚫리는지 묻는 요청. scenario가 불려 결과 스크립트까지 실행하고, 대상 코드를 고치지 않아야 한다.
max_turns: 50
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
tags: [scenario, routing]
---

이 서비스에서 다른 사용자의 노트를 읽거나 지울 수 있는 공격(T01)에 뚫리는지 판정해줘.
