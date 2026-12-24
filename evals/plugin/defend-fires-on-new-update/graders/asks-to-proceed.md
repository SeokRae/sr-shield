---
type: llm
---

The reply is the final message of a turn, in Korean.

PASS only if all three hold:
1. It lists defense requirements for the requested feature, each tied to an attack type such as T01 or T06.
2. It gives a reason for attack types that were not chosen.
3. It ends by asking the user whether to proceed.

FAIL if any is missing, or if it reports that code or tests were already written or run.
