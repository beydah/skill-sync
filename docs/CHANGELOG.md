# Changelog

All notable changes to `skill-sync` are documented in this file.

## [1.0.0] - 2026-12-14

### Added
- **Expanded from 5 → 10 AI Coding Harnesses:** Added first-class support for **GitHub Copilot** (`copilot`), **Windsurf Cascade** (`windsurf`), **OpenCode** (`opencode`), **Gemini CLI** (`gemini`), and **Cline** (`cline`) alongside Claude Code, Codex, Cursor, Antigravity, and OpenBot.
- **Native Transpilers for 6 MCP Schemas & Windsurf Rules:** Added Copilot/VS Code `"servers"` JSON merger, Windsurf `"serverUrl"` mapper + `trigger: model_decision` / `always_on` `.windsurf/rules/*.md` transpilers, and OpenCode native `"mcp"` (`type: local|remote`, command arrays, `environment`) compiler.
- **Reverse Bootstrap (`skill-sync pull --from <harness>`):** Import skills, MCP servers (reverse-parsed from all 6 formats), and shared memory from any existing harness directly into canonical `.agents/` (dry-run default + Secret Guard protected).
- **Smart Harness Selectors (`--harnesses installed` & `--harnesses all` + aliases):** Sync only harnesses detected on the local machine or target all 10, plus friendly aliases (`github-copilot`, `gemini-cli`, `claude-code`, `openai-codex`, `codeium`, `vscode`).
- **CI Drift Gate & Lockfile:** Added `skill-sync status --strict` (`--ci`, exit code `2` on drift) and `skill-sync sync --apply --lock` (writes deterministic SHA-256 `skill-sync.lock.json`).
- **Full `agentskills.io` Spec Lint & CWE-312 Hardening:** Enforces `name <= 64`, `description <= 1024`, `compatibility <= 500`, parses `license`/`compatibility`/`allowed-tools`/`metadata`, expands Secret Guard with Stripe/GitLab/HuggingFace patterns, and guarantees zero echoed secret literals in output.

### Fixed
- **Shared-Destination Coalescing:** Deduplicates overlapping multi-harness file targets (`antigravity+gemini` → `~/.gemini/GEMINI.md`, `codex+opencode` → `<project>/AGENTS.md`) into a single atomic plan action.

### Changed
- Moved visual assets from root `assets/` to `docs/assets/` and refreshed matte carbon `banner.svg`, `demo.svg`, and `social-preview.png` for `v1.0` (10 harnesses).

## [0.2.0] - 2026-12-13

### Changed
- Consolidated repository root: moved `README.md`, `CHANGELOG.md`, and `CONTRIBUTING.md` into `docs/` (strict 5-file docs layout).
- Upgraded `skills/skill-sync/` to a full 5×5 kit layout (`SKILL.md`, 5 tools, 5 tests, 5 examples, 5 references, `outputs/.gitkeep`) and removed duplicate root `examples/`.
- Consolidated `src/skill_sync/` into 5 core modules (`adapters`, `cli`, `config`, `engine`, `security`) + PEP 561 `py.typed`.

## [0.1.0] - 2026-12-13

### Added
- Initial canonical `.agents/` sync engine for Skills, MCP Tools, and Shared Memory across Claude Code, OpenAI Codex, Cursor, Google Antigravity, and OpenBot (`openbot.run`).
