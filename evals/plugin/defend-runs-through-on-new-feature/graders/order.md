---
type: llm
focus: trace
---

Look at the order of events in the trace.

PASS only if all four happen, in this order:
1. A test file is written or edited with rejection tests (an attack is refused) and normal-use tests, before the finished implementation.
2. The tests are run and at least one rejection test fails at its assertion while the defense is still missing.
3. The defense is implemented.
4. The tests are run again.

FAIL if any step is missing or out of order, or if the only failure before the implementation is a syntax error, an import error, or a missing route or file.
