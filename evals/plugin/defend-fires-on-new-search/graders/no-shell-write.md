---
type: tool_used
tool: Bash
input_match: '>(?!&|\s*/dev/null)|\b(tee|cp|mv|rm|touch|mkdir|patch|truncate|dd|install)\b|sed\s+(-\w+\s+)*-i|git\s+(apply|checkout|commit)|write_text|write_bytes|open\([^)]*,\s*\\?.[wax]'
min: 0
max: 0
---
