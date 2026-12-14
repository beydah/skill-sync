# Supported Harnesses & Path Matrix (10 Harnesses)

`skill-sync` supports **global (`$HOME`)** and **project-scoped (`--project <dir>`)** synchronization across **10 AI coding harnesses**, with native transpilers for **6 distinct MCP schemas** and **4 skill/rule layouts**.

Use `--harnesses all` (default), `--harnesses installed` (sync only detected harnesses), or any comma-separated list including friendly aliases (`claude-code`, `openai-codex`, `google-antigravity`, `github-copilot`, `vscode`, `codeium`, `gemini-cli`).

## Global Scope (default)

| # | Harness ID | Display Name | Skills | MCP Tools (Format) | Memory / Rules |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 01 | `claude` | Claude Code | `~/.claude/skills/<slug>/` | `~/.claude.json` (`mcpServers`) | `~/.claude/CLAUDE.md` |
| 02 | `codex` | OpenAI Codex | `~/.codex/skills/<slug>/` | `~/.codex/config.toml` (`[mcp_servers.*]`) | `~/.codex/AGENTS.md` |
| 03 | `cursor` | Cursor | `~/.cursor/skills/<slug>/` + `rules/skill-<slug>.mdc` | `~/.cursor/mcp.json` (`mcpServers`) | `~/.cursor/rules/shared-memory.mdc` |
| 04 | `antigravity` | Google Antigravity | `~/.gemini/antigravity/skills/<slug>/` | `~/.gemini/config/mcp_config.json` (`mcpServers`) | `~/.gemini/GEMINI.md` |
| 05 | `openbot` | OpenBot (`openbot.run`) | `~/.openbot/skills/<slug>/` + `skills.yaml` | `~/.openbot/mcp-servers.json` (`servers[]`) | `~/.openbot/memory.md` |
| 06 | `copilot` | GitHub Copilot | `~/.copilot/skills/<slug>/` | `~/.copilot/mcp-config.json` (`servers`) | `~/.copilot/copilot-instructions.md` |
| 07 | `windsurf` | Windsurf (Cascade) | `~/.codeium/windsurf/skills/<slug>/` + `rules/skill-<slug>.md` | `~/.codeium/windsurf/mcp_config.json` (`serverUrl`) | `~/.codeium/windsurf/memories/global_rules.md` |
| 08 | `opencode` | OpenCode | `~/.config/opencode/skills/<slug>/` | `~/.config/opencode/opencode.json` (`mcp` local/remote) | `~/.config/opencode/AGENTS.md` |
| 09 | `gemini` | Gemini CLI | `~/.gemini/skills/<slug>/` | `~/.gemini/settings.json` (`mcpServers`) | `~/.gemini/GEMINI.md` |
| 10 | `cline` | Cline | `~/.cline/skills/<slug>/` | `~/.cline/cline_mcp_settings.json` (`mcpServers`) | `~/.cline/rules/shared-memory.md` |

## Project Scope (`--project <dir>`)

| # | Harness ID | Skills | MCP Tools | Memory / Rules |
| :-: | :--- | :--- | :--- | :--- |
| 01 | `claude` | `<dir>/.claude/skills/<slug>/` | `<dir>/.mcp.json` | `<dir>/CLAUDE.md` |
| 02 | `codex` | `<dir>/.codex/skills/<slug>/` | `<dir>/.codex/config.toml` | `<dir>/AGENTS.md` |
| 03 | `cursor` | `<dir>/.cursor/skills/<slug>/` + `<dir>/.cursor/rules/skill-<slug>.mdc` | `<dir>/.cursor/mcp.json` | `<dir>/.cursor/rules/shared-memory.mdc` |
| 04 | `antigravity` | `<dir>/.agents/skills/<slug>/` | `<dir>/.agents/mcp_config.json` | `<dir>/.agents/rules/shared-memory.md` |
| 05 | `openbot` | `<dir>/.openbot/skills/<slug>/` + `<dir>/.openbot/skills.yaml` | `<dir>/.openbot/mcp-servers.json` | `<dir>/.openbot/memory.md` |
| 06 | `copilot` | `<dir>/.github/skills/<slug>/` | `<dir>/.vscode/mcp.json` | `<dir>/.github/copilot-instructions.md` |
| 07 | `windsurf` | `<dir>/.windsurf/skills/<slug>/` + `<dir>/.windsurf/rules/skill-<slug>.md` | `<dir>/.windsurf/mcp_config.json` | `<dir>/.windsurf/rules/shared-memory.md` |
| 08 | `opencode` | `<dir>/.opencode/skills/<slug>/` | `<dir>/opencode.json` | `<dir>/AGENTS.md` |
| 09 | `gemini` | `<dir>/.gemini/skills/<slug>/` | `<dir>/.gemini/settings.json` | `<dir>/GEMINI.md` |
| 10 | `cline` | `<dir>/.cline/skills/<slug>/` | `<dir>/.cline/cline_mcp_settings.json` | `<dir>/.clinerules/shared-memory.md` |

## Native MCP Schema Conversions

1. **Standard `mcpServers` JSON (`claude`, `cursor`, `antigravity`, `gemini`, `cline`):** Non-destructive merge under `"mcpServers"`, preserving unrelated settings keys (`theme`, `model`, etc.).
2. **VS Code / GitHub Copilot (`copilot`):** Non-destructive merge under `"servers"` root key (`.vscode/mcp.json` / `mcp-config.json`).
3. **Windsurf Cascade (`windsurf`):** Automatically maps canonical remote `"url"` → `"serverUrl"` inside `"mcpServers"`.
4. **OpenCode (`opencode`):** Compiles stdio entries into `{"type": "local", "command": [cmd, ...args], "environment": {...}, "enabled": true}` and HTTP entries into `{"type": "remote", "url": "...", "enabled": true}` under the `"mcp"` root key while preserving `$schema`, `model`, and `provider`.
5. **OpenAI Codex (`codex`):** Updates only the managed `# >>> skill-sync:mcp:start` block in `config.toml` (`[mcp_servers.<id>]`).
6. **OpenBot (`openbot`):** Compiles tenant-ready `mcp-servers.json` (`servers[]` with explicit `transport: "stdio" | "http"`) and `skills.yaml` (`slug`, `title`, `summary`, `instructions`, `tools`). Pass `--openbot-dir <DIR>` for self-hosted [CopilotKit/OpenBot](https://github.com/CopilotKit/OpenBot) packages.

## Shared-Destination Coalescing

When two active harnesses resolve to the exact same destination path:
- **Global `antigravity` + `gemini`** → `~/.gemini/GEMINI.md` (coalesced as `antigravity+gemini`)
- **Project `codex` + `opencode`** → `<dir>/AGENTS.md` (coalesced as `codex+opencode`)

`skill-sync` deduplicates destination paths at plan time so every file is diffed, counted, and written exactly once.
