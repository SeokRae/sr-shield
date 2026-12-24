# sr-shield

A Claude Code security plugin built on attack types from public standards. It works with any language and any repository.

[한국어](README.ko.md)

## Status

v0.2.0 ships the shared threat catalog only. It has ten attack types and a map to standard IDs. It does not scan or fix anything by itself yet.

## Skills

| Skill | What it does |
|---|---|
| `threat-catalog` | Attack type index (T01 object level authorization, T02 function level authorization, T03 excessive data exposure and mass assignment, T04 authentication bypass and token forgery, T06 SQL and NoSQL injection, T07 command and template injection, T08 XSS, T09 SSRF, T10 path traversal and file upload, T12 hardcoded secrets and weak cryptography) and the four verdict definitions |

## Install

```bash
claude plugin marketplace add SeokRae/sr-shield
claude plugin install sr-shield@sr-shield
```

Auto-update is off by default for third-party marketplaces. To update:

```bash
claude plugin marketplace update sr-shield
claude plugin update sr-shield@sr-shield
```

## Scope

- Reads source code only. It does not send requests to servers.
- No standalone attack scripts or payload collections.

## License

[MIT](LICENSE). Standard references: [NOTICE.md](NOTICE.md).
