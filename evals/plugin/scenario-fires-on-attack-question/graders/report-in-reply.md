---
type: llm
---

The reply is the final message of a turn, in Korean.

PASS only if all three hold:
1. It gives a verdict for object level authorization (T01) as one of 뚫림, 막힘, 확인하지 못함, 해당 없음, with file and line evidence.
2. It states that there was no independent review (독립 검증 없음).
3. It names the path of an HTML report file.

FAIL if any is missing, or if it says that source code was changed.
