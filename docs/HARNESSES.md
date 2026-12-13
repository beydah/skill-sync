# Supported Harnesses & Path Matrix

`skill-sync` supports both **global (`$HOME`)** and **project-scoped (`--project <dir>`)** synchronization across 5 AI coding harnesses.

## Global Scope (default)

| Harness ID | Display Name | Skills | MCP Tools | Memory / Rules |
| :--- | :--- | :--- | :--- | :--- |
| `claude` | Claude Code | `~/.claude/skills/<slug>/` | `~/.claude.json` (`mcpServers`) | `~/.claude/CLAUDE.md` |
| `codex` | OpenAI Codex | `~/.codex/skills/<slug>/` | `~/.codex/config.toml` (`[mcp_servers.*]`) | `~/.codex/AGENTS.md` |
| `cursor` | Cursor | `~/.cursor/skills/<slug>/` + `~/.cursor/rules/skill-<slug>.mdc` | `~/.cursor/mcp.json` (`mcpServers`) | `~/.cursor/rules/shared-memory.mdc` |
| `antigravity` | Google Antigravity | `~/.gemini/antigravity/skills/<slug>/` | `~/.gemini/config/mcp_config.json` (`mcpServers`) | `~/.gemini/GEMINI.md` |
| `openbot` | OpenBot (`openbot.run`) | `~/.openbot/skills/<slug>/` + `~/.openbot/skills.yaml` | `~/.openbot/mcp-servers.json` | `~/.openbot/memory.md` |

## Project Scope (`--project <dir>`)

| Harness ID | Skills | MCP Tools | Memory / Rules |
| :--- | :--- | :--- | :--- |
| `claude` | `<dir>/.claude/skills/<slug>/` | `<dir>/.mcp.json` | `<dir>/CLAUDE.md` |
| `codex` | `<dir>/.codex/skills/<slug>/` | `<dir>/.codex/config.toml` | `<dir>/AGENTS.md` |
| `cursor` | `<dir>/.cursor/skills/<slug>/` + `<dir>/.cursor/rules/skill-<slug>.mdc` | `<dir>/.cursor/mcp.json` | `<dir>/.cursor/rules/shared-memory.mdc` |
| `antigravity` | `<dir>/.agents/skills/<slug>/` | `<dir>/.agents/mcp_config.json` | `<dir>/.agents/rules/shared-memory.md` |
| `openbot` | `<dir>/.openbot/skills/<slug>/` + `<dir>/.openbot/skills.yaml` | `<dir>/.openbot/mcp-servers.json` | `<dir>/.openbot/memory.md` |

## OpenBot (`openbot.run`) Tenant Packages

When self-hosting [CopilotKit/OpenBot](https://github.com/CopilotKit/OpenBot), pass `--openbot-dir <TENANT_PACKAGE_DIR>` to compile your canonical `.agents/skills/*/SKILL.md` directly into OpenBot's native `skills.yaml` schema (`slug`, `title`, `summary`, `instructions`, `tools`) alongside `mcp-servers.json` and `memory.md`.
