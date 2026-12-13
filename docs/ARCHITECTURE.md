# Architecture & Security

`skill-sync` runs on **100% Python 3.10+ standard library** with zero third-party runtime dependencies so it starts in milliseconds, works offline, and behaves identically across macOS, Linux, and Windows.

## Pipeline

```text
Canonical Source (.agents/)
  ├── skills/*/SKILL.md  ──► skills.py   ──► Native copies / symlinks (LOCAL.md immune)
  │                                      ──► Cursor .cursor/rules/skill-*.mdc
  │                                      ──► OpenBot (openbot.run) skills.yaml
  ├── mcp.json           ──► mcp.py      ──► JSON merge (Claude, Cursor, Antigravity)
  │                          (Secret     ──► Managed TOML block (Codex config.toml)
  │                           Guard)     ──► OpenBot mcp-servers.json
  └── memory/MEMORY.md   ──► memory.py   ──► Managed marker block (CLAUDE.md, AGENTS.md,
                                              GEMINI.md, OpenBot memory.md)
                                         ──► Cursor alwaysApply .mdc rule
```

## Module Map (`src/skill_sync/`)

- `config.py` — Canonical `.agents/` discovery and optional `skill-sync.toml` loader.
- `harnesses.py` — Registry mapping `claude`, `codex`, `cursor`, `antigravity`, and `openbot` to global and `--project` paths.
- `skills.py` — Zero-dependency YAML frontmatter parser, linter, portable file collector, Cursor `.mdc` transpiler, and OpenBot `skills.yaml` compiler.
- `mcp.py` — Secret-validated canonical MCP loader plus idempotent JSON, Codex TOML, and OpenBot JSON mergers.
- `memory.py` — Non-destructive Markdown sync using `<!-- skill-sync:memory:start/end -->` markers.
- `security.py` — Secret scanner, portable skill slug validation, and symlink traversal guard.
- `hash_util.py` — LF-normalized SHA-256 hashing and unified diff generator.
- `engine.py` — Pure dry-run planner (`build_plan`), applier (`apply_plan`), diagnostics (`run_doctor`), and bootstrapper (`init_workspace`).
- `cli.py` — Subcommand CLI (`init`, `sync`, `status`, `diff`, `doctor`, `lint`, `list`) with `--json` output.

## Security Model

1. **Dry-run by default:** `skill-sync sync` never writes until `--apply` is passed.
2. **Secret Guard:** Blocks plaintext API keys (`sk-`, `sk-ant-`, `ghp_`, `gho_`, `github_pat_`, `AIza`, `AKIA`, `xox`, PEM blocks) and literal sensitive env values; enforces `${ENV_VAR}` placeholders.
3. **Symlink guard:** Copy mode refuses symlinked source skills and symlinked destinations.
4. **Scoped pruning:** `--prune` touches only actively synced skill folders and never deletes `LOCAL.md`, `CLAUDE.local.md`, `outputs/`, or `state/`.
5. **Non-destructive merges:** Preserves unrelated JSON keys, Codex TOML settings, and personal Markdown notes outside managed markers.
