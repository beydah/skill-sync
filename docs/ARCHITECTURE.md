# Architecture

`skill-sync` is intentionally built on **100% Python 3.10+ standard library** with zero third-party runtime dependencies so it starts instantaneously, works offline, and runs cleanly across Linux, macOS, and Windows.

## Pipeline

```text
Canonical Source (.agents/)
  ├── skills/*/SKILL.md  ──► skills.py   ──► Native copies / symlinks
  │                                      ──► Cursor .cursor/rules/skill-*.mdc
  │                                      ──► OpenBot skills.yaml
  ├── mcp.json           ──► mcp.py      ──► JSON merge (Claude, Cursor, Antigravity)
  │                          (Secret     ──► Managed TOML block (Codex config.toml)
  │                           Guard)     ──► OpenBot mcp-servers.json
  └── memory/MEMORY.md   ──► memory.py   ──► Managed marker block (CLAUDE.md, AGENTS.md,
                                              GEMINI.md, OpenBot memory.md)
                                         ──► Cursor alwaysApply .mdc rule
```

## Module Map

- `config.py` — Resolves canonical `.agents/` sources and optional `skill-sync.toml` defaults.
- `harnesses.py` — Registry mapping each harness ID (`claude`, `codex`, `cursor`, `antigravity`, `openbot`) to exact target paths and transpiler formats.
- `skills.py` — Zero-dependency YAML frontmatter parser, linter, portable file collector, Cursor `.mdc` renderer, and OpenBot `skills.yaml` compiler.
- `mcp.py` — Secret-validated canonical MCP loader plus idempotent JSON, Codex TOML, and OpenBot JSON mergers.
- `memory.py` — Non-destructive Markdown block merger using `<!-- skill-sync:memory:start/end -->` comments.
- `security.py` — Regex token/secret scanner, portable skill name validation, and symlink traversal guard.
- `hash_util.py` — LF-normalized SHA-256 content hashing and unified diff generator.
- `engine.py` — Pure dry-run planner (`build_plan`), filesystem applier (`apply_plan`), diagnostics (`run_doctor`), and workspace initializer (`init_workspace`).
- `cli.py` — Subcommand router with ANSI output (`NO_COLOR`-aware) and structured `--json` mode.
