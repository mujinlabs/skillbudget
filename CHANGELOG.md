# Changelog

## 0.1.0 — 2026-06-22
- Initial release. `skillbudget scan` measures the always-loaded agent context
  (CLAUDE.md / AGENTS.md, Claude Code skill frontmatter, always-apply Cursor
  rules) against a token budget and exits non-zero when over — a CI gate against
  context bloat. Skill *bodies* and glob-scoped rules are reported separately as
  on-invocation cost (they don't count against the always-on budget).
  Zero dependencies (estimates tokens); `pip install mujin-skillbudget[accurate]`
  adds `tiktoken` for exact counts. `--json`, `--budget`, `--no-fail`.
