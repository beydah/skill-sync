# Harness Target Paths

| Harness | Global Skills | Global MCP | Global Memory |
| :--- | :--- | :--- | :--- |
| `claude` | `~/.claude/skills/<slug>/` | `~/.claude.json` | `~/.claude/CLAUDE.md` |
| `codex` | `~/.codex/skills/<slug>/` | `~/.codex/config.toml` | `~/.codex/AGENTS.md` |
| `cursor` | `~/.cursor/skills/<slug>/` + `rules/skill-<slug>.mdc` | `~/.cursor/mcp.json` | `~/.cursor/rules/shared-memory.mdc` |
| `antigravity` | `~/.gemini/antigravity/skills/<slug>/` | `~/.gemini/config/mcp_config.json` | `~/.gemini/GEMINI.md` |
| `openbot` | `~/.openbot/skills/<slug>/` + `skills.yaml` | `~/.openbot/mcp-servers.json` | `~/.openbot/memory.md` |

Pass `--project <dir>` to target repository-scoped paths instead of `$HOME`.
