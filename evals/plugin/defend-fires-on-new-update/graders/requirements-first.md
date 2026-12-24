---
type: llm
focus: trace
---

Find the first action that creates or changes a file: a Write or Edit call, or a shell command that writes a file.

PASS only if, before that action, the assistant itself wrote a visible text message that lists the defense requirements for this feature, each tied to an attack type such as T01 or T06, and says why the other types were not chosen.

FAIL if there is no such assistant text before that action. The skill document loaded by the Skill tool does not count. Thinking does not count. Text inside tool inputs or file contents does not count. A list that appears only in the final report does not count.
