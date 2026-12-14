# Harness Target Paths (10 Supported)

| Harness | Global Skills | Global MCP (Format) | Global Memory |
| :--- | :--- | :--- | :--- |
| `claude` | `~/.claude/skills/<slug>/` | `~/.claude.json` (`mcpServers`) | `~/.claude/CLAUDE.md` |
| `codex` | `~/.codex/skills/<slug>/` | `~/.codex/config.toml` (`[mcp_servers.*]`) | `~/.codex/AGENTS.md` |
| `cursor` | `~/.cursor/skills/<slug>/` + `rules/skill-<slug>.mdc` | `~/.cursor/mcp.json` (`mcpServers`) | `~/.cursor/rules/shared-memory.mdc` |
| `antigravity` | `~/.gemini/antigravity/skills/<slug>/` | `~/.gemini/config/mcp_config.json` (`mcpServers`) | `~/.gemini/GEMINI.md` |
| `openbot` | `~/.openbot/skills/<slug>/` + `skills.yaml` | `~/.openbot/mcp-servers.json` (`servers[]`) | `~/.openbot/memory.md` |
| `copilot` | `~/.copilot/skills/<slug>/` | `~/.copilot/mcp-config.json` (`servers`) | `~/.copilot/copilot-instructions.md` |
| `windsurf` | `~/.codeium/windsurf/skills/<slug>/` + `rules/skill-<slug>.md` | `~/.codeium/windsurf/mcp_config.json` (`serverUrl`) | `~/.codeium/windsurf/memories/global_rules.md` |
| `opencode` | `~/.config/opencode/skills/<slug>/` | `~/.config/opencode/opencode.json` (`mcp` local/remote) | `~/.config/opencode/AGENTS.md` |
| `gemini` | `~/.gemini/skills/<slug>/` | `~/.gemini/settings.json` (`mcpServers`) | `~/.gemini/GEMINI.md` |
| `cline` | `~/.cline/skills/<slug>/` | `~/.cline/cline_mcp_settings.json` (`mcpServers`) | `~/.cline/rules/shared-memory.md` |

Pass `--project <dir>` for repository-scoped paths (e.g., `.github/skills`, `.vscode/mcp.json`, `.windsurf/rules`, `opencode.json`, `.clinerules/shared-memory.md`) and `--harnesses installed` to target only detected harnesses.
