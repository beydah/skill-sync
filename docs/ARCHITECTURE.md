# Architecture & Security

`skill-sync` runs on **100% Python 3.10+ standard library** with zero third-party runtime dependencies so it starts in milliseconds, works offline, and behaves identically across macOS, Linux, and Windows.

## Pipeline

```text
Canonical Source (.agents/)  ◄── skill-sync pull --from <harness>
  ├── skills/*/SKILL.md  ──► adapters.py ──► Native dir copies / symlinks (all 10, LOCAL.md immune)
  │   (agentskills.io)                   ──► Cursor .cursor/rules/skill-*.mdc
  │                                      ──► Windsurf .windsurf/rules/skill-*.md (model_decision)
  │                                      ──► OpenBot (openbot.run) skills.yaml
  ├── mcp.json           ──► adapters.py ──► Standard JSON merge (Claude, Cursor, Antigravity, Gemini, Cline)
  │   (CWE-312 Secret                    ──► VS Code / Copilot JSON merge (`servers` root key)
  │    Guard)                            ──► Windsurf JSON merge (`url` -> `serverUrl`)
  │                                      ──► OpenCode JSON merge (`mcp` local/remote schema)
  │                                      ──► Managed TOML block (Codex config.toml)
  │                                      ──► OpenBot mcp-servers.json (`servers[]`)
  └── memory/MEMORY.md   ──► adapters.py ──► Managed marker block (CLAUDE.md, AGENTS.md, GEMINI.md,
                                              copilot-instructions.md, global_rules.md, .clinerules/, memory.md)
                                         ──► Cursor `alwaysApply: true` .mdc / Windsurf `trigger: always_on` .md
```

## Module Map (`src/skill_sync/` — 5 core modules)

- `config.py` — Canonical `.agents/` discovery, `skill-sync.toml` loader, 10-harness path registry, friendly aliases, and `--harnesses all|installed` auto-detection.
- `adapters.py` — Zero-dependency parsers, `agentskills.io` frontmatter parser, 10-harness native transpilers (6 MCP schemas + Cursor `.mdc` + Windsurf `.md` + OpenBot `skills.yaml`), and reverse `pull` extractors.
- `security.py` — CWE-312 redacted Secret Guard (`${ENV_VAR}` enforcement, zero echoed secret literals), `agentskills.io` spec limits (`name <= 64`, `description <= 1024`, `compatibility <= 500`), symlink guards, LF-normalized SHA-256 hashing, and unified diffs.
- `engine.py` — Pure dry-run planner (`build_plan`) with shared-destination coalescing, applier (`apply_plan`), deterministic SHA-256 lockfile writer (`skill-sync.lock.json`), reverse importer (`pull_from_harness`), 10-harness diagnostics (`run_doctor`), and bootstrapper (`init_workspace`).
- `cli.py` — Subcommand CLI (`init`, `pull`, `sync`, `status --strict`, `diff`, `doctor`, `lint`, `list`) with ANSI output and `--json`.

## Security Model

1. **Dry-run by default:** Both `skill-sync sync` and `skill-sync pull` never write until `--apply` is passed.
2. **CWE-312 Redacted Secret Guard:** Blocks plaintext API keys (`sk-`, `sk-ant-`, `sk_live_`, `ghp_`, `gho_`, `github_pat_`, `glpat-`, `hf_`, `AIza`, `AKIA`, `xox`, PEM blocks) and literal sensitive env values across both forward `sync` and reverse `pull`. Findings emit only static rule IDs and key paths — matched values are never echoed to stdout, stderr, or JSON logs.
3. **Symlink guard:** Copy mode refuses symlinked source skills and symlinked destinations.
4. **Scoped pruning:** `--prune` touches only actively synced skill folders and never deletes `LOCAL.md`, `CLAUDE.local.md`, `outputs/`, or `state/`.
5. **Non-destructive merges & deterministic lockfiles:** Preserves unrelated JSON keys, Codex TOML tables, and personal Markdown notes outside managed markers; `--lock` emits `skill-sync.lock.json` for reproducible CI verification via `skill-sync status --strict` (exit code `2` on drift).
