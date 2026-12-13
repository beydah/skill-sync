# Changelog

All notable changes to `skill-sync` are documented in this file.

## [0.2.0] - 2026-12-13

### Changed
- Consolidated repository root: moved `README.md`, `CHANGELOG.md`, and `CONTRIBUTING.md` into `docs/` (strict 5-file docs layout).
- Upgraded `skills/skill-sync/` to a full 5×5 kit layout (`SKILL.md`, 5 tools, 5 tests, 5 examples, 5 references, `outputs/.gitkeep`) and removed duplicate root `examples/`.
- Added PEP 561 `src/skill_sync/py.typed` marker and copy-pasteable AI Agent setup prompt in `docs/README.md`.
- Redesigned minimal launch-grade `banner.svg`, `demo.svg`, and `social-preview.png`.

## [0.1.0] - 2026-12-13

### Added
- Canonical `.agents/` sync engine for **Skills (`SKILL.md`)**, **MCP Tools (`mcp.json`)**, and **Shared Memory (`MEMORY.md`)** across **Claude Code**, **OpenAI Codex**, **Cursor**, **Google Antigravity**, and **OpenBot (`openbot.run`)**.
- Built-in Secret Guard (`${ENV_VAR}` enforcement), SHA-256 drift detection, dry-run default, `--mode copy|symlink`, and `LOCAL.md` immunity.
