# Architecture & Security

`skill-sync` runs on **100% Python 3.10+ standard library** with zero third-party runtime dependencies so it starts in milliseconds, works offline, and behaves identically across macOS, Linux, and Windows.

## Pipeline

```text
Canonical Source (.agents/)
  ├── skills/*/SKILL.md  ──► adapters.py ──► Native copies / symlinks (LOCAL.md immune)
  │                                      ──► Cursor .cursor/rules/skill-*.mdc
  │                                      ──► OpenBot (openbot.run) skills.yaml
  ├── mcp.json           ──► adapters.py ──► JSON merge (Claude, Cursor, Antigravity)
  │                          (Secret     ──► Managed TOML block (Codex config.toml)
  │                           Guard)     ──► OpenBot mcp-servers.json
  └── memory/MEMORY.md   ──► adapters.py ──► Managed marker block (CLAUDE.md, AGENTS.md,
                                              GEMINI.md, OpenBot memory.md)
                                         ──► Cursor alwaysApply .mdc rule
```

## Module Map (`src/skill_sync/` — 5 core modules)

- `config.py` — Canonical `.agents/` discovery, `skill-sync.toml` loader, and 5-harness path registry (`claude`, `codex`, `cursor`, `antigravity`, `openbot`).
- `adapters.py` — Zero-dependency parsers & transpilers for Skills (`SKILL.md`, Cursor `.mdc`, OpenBot `skills.yaml`), MCP (`mcp.json`, Codex TOML, OpenBot JSON), and Memory (`MEMORY.md` managed blocks).
- `security.py` — Secret Guard (`${ENV_VAR}` checks), portable skill slug & symlink guards, LF-normalized SHA-256 hashing, and unified diff utilities.
- `engine.py` — Pure dry-run planner (`build_plan`), applier (`apply_plan`), diagnostics (`run_doctor`), and bootstrapper (`init_workspace`).
- `cli.py` — Subcommand CLI (`init`, `sync`, `status`, `diff`, `doctor`, `lint`, `list`) with ANSI output and `--json`.

## Security Model

1. **Dry-run by default:** `skill-sync sync` never writes until `--apply` is passed.
2. **Secret Guard:** Blocks plaintext API keys (`sk-`, `sk-ant-`, `ghp_`, `gho_`, `github_pat_`, `AIza`, `AKIA`, `xox`, PEM blocks) and literal sensitive env values; enforces `${ENV_VAR}` placeholders.
3. **Symlink guard:** Copy mode refuses symlinked source skills and symlinked destinations.
4. **Scoped pruning:** `--prune` touches only actively synced skill folders and never deletes `LOCAL.md`, `CLAUDE.local.md`, `outputs/`, or `state/`.
5. **Non-destructive merges:** Preserves unrelated JSON keys, Codex TOML settings, and personal Markdown notes outside managed markers.
