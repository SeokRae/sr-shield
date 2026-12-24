# sr-shield

A Claude Code security plugin built on attack types from public standards. It works with any language and any repository.

[한국어](README.ko.md)

## Status

v0.1.0 ships the shared threat catalog only. It has two attack types. It does not scan or fix anything by itself yet.

## Skills

| Skill | What it does |
|---|---|
| `threat-catalog` | Attack type index (T01 object level authorization, T06 SQL and NoSQL injection) and the four verdict definitions |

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
