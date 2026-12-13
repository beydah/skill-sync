# Changelog

All notable changes to `skill-sync` are documented in this file.

## [0.1.0] - 2026-12-13

### Added
- Canonical `.agents/` sync engine for **Skills (`SKILL.md`)**, **MCP Tools (`mcp.json`)**, and **Shared Memory (`MEMORY.md`)**.
- Full 5-harness support: **Claude Code**, **OpenAI Codex**, **Cursor**, **Google Antigravity**, and **OpenBot (`openbot.run`)**.
- Native transpilers: Cursor `.mdc` rules, Codex managed `[mcp_servers.*]` TOML blocks, and OpenBot `skills.yaml` + `mcp-servers.json`.
- Built-in **Secret Guard** enforcing `${ENV_VAR}` placeholders in MCP configs and scanning skills/memory for leaked tokens.
- Dry-run default, `--apply`, `--mode copy|symlink` (with Windows fallback), `--prune` with `LOCAL.md` immunity, SHA-256 drift detection, and `--json` output across all commands (`init`, `sync`, `status`, `diff`, `doctor`, `lint`, `list`).
- Built-in reusable Agent Skill (`skills/skill-sync/SKILL.md`), starter kit (`examples/starter-kit/`), and cross-platform CI matrix.
