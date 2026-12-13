<div align="center">

<img src="./assets/banner.svg" alt="skill-sync banner" width="100%" />

# skill-sync

**One canonical `.agents/` source. Synced across Claude Code, Codex, Cursor, Antigravity, and OpenBot.**

Sync **Skills (`SKILL.md`)**, **MCP Tools**, and **Shared Memory** across all 5 AI coding harnesses — with dry-run previews, SHA-256 drift detection, `LOCAL.md` override protection, and a built-in secret guard.

[![Harnesses: 5 Supported](https://img.shields.io/badge/harnesses-5%20supported-6366f1?style=flat-square)](#supported-harnesses--formats)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-10b981?style=flat-square)](#why-skill-sync)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg?style=flat-square)](./LICENSE)
[![Release](https://img.shields.io/github/v/release/beydah/skill-sync?style=flat-square)](https://github.com/beydah/skill-sync/releases)

</div>

---

## Stop copy-pasting prompts, MCP configs, and memory across 5 AI tools

Every AI coding harness speaks a slightly different dialect:
- **Claude Code** wants `~/.claude/skills/`, `.mcp.json`, and `CLAUDE.md`
- **OpenAI Codex** wants `~/.codex/skills/`, TOML `[mcp_servers.*]` in `config.toml`, and `AGENTS.md`
- **Cursor** wants `.cursor/skills/`, `.cursor/rules/*.mdc`, and `mcp.json`
- **Google Antigravity** wants `~/.gemini/antigravity/skills/`, `mcp_config.json`, and `GEMINI.md`
- **OpenBot ([openbot.run](https://openbot.run))** wants compiled `skills.yaml` (slug/title/summary/instructions/tools), `mcp-servers.json`, and `memory.md`

Edit once in your canonical `.agents/` repo. **`skill-sync` compiles, merges, and verifies all 5 in under 50ms — with zero runtime dependencies.**

<div align="center">
  <img src="./assets/demo.svg" alt="skill-sync terminal demo" width="100%" />
</div>

---

## Quickstart (30 seconds)

### Install

```bash
# Run ephemerally with uvx (fastest — zero permanent install)
uvx --from git+https://github.com/beydah/skill-sync.git skill-sync --help

# Or install globally with uv / pipx / pip
uv tool install git+https://github.com/beydah/skill-sync.git
# pipx install git+https://github.com/beydah/skill-sync.git
# pip install git+https://github.com/beydah/skill-sync.git
```

### Bootstrap & Sync

```bash
# 1. Create canonical .agents/{skills, mcp.json, memory/MEMORY.md} + skill-sync.toml
skill-sync init

# 2. Preview every change (dry-run is the default — nothing written yet)
skill-sync sync

# 3. Apply across Claude Code, Codex, Cursor, Antigravity, and OpenBot
skill-sync sync --apply

# 4. Verify zero drift, lint rules, and secret hygiene
skill-sync doctor
```

---

## Supported Harnesses & Formats

| Harness | Skills Target | MCP Tools Target | Shared Memory / Rules | Native Transpilation |
| :--- | :--- | :--- | :--- | :--- |
| **Claude Code** | `~/.claude/skills/<slug>/` | `~/.claude.json` (`.mcp.json` in `--project`) | `~/.claude/CLAUDE.md` (`CLAUDE.md`) | Preserves non-MCP keys & user notes |
| **OpenAI Codex** | `~/.codex/skills/<slug>/` | `~/.codex/config.toml` | `~/.codex/AGENTS.md` (`AGENTS.md`) | Managed `[mcp_servers.<id>]` TOML block |
| **Cursor** | `~/.cursor/skills/<slug>/` + `.cursor/rules/skill-<slug>.mdc` | `~/.cursor/mcp.json` | `~/.cursor/rules/shared-memory.mdc` | Auto-generates `.mdc` frontmatter |
| **Google Antigravity** | `~/.gemini/antigravity/skills/<slug>/` (`.agents/skills/`) | `~/.gemini/config/mcp_config.json` | `~/.gemini/GEMINI.md` | Preserves existing MCP servers |
| **OpenBot (`openbot.run`)** | `~/.openbot/skills/` + **`skills.yaml`** | `~/.openbot/mcp-servers.json` | `~/.openbot/memory.md` | Compiles CopilotKit OpenBot `skills.yaml` |

> Need workspace-scoped sync instead of global `$HOME`? Pass `--project /path/to/repo`.
> Targeting a self-hosted OpenBot tenant package folder? Pass `--openbot-dir /path/to/tenant`.
> Full path matrix: [docs/HARNESSES.md](./docs/HARNESSES.md).

---

## Why `skill-sync`?

| Capability | `skill-sync` | Manual Dotfiles | Rules-Only Syncers | Hosted Memory SaaS |
| :--- | :---: | :---: | :---: | :---: |
| Syncs **Skills + MCP Tools + Memory** | **Yes** | Manual | Rules only | Memory only |
| **Claude + Codex + Cursor + Antigravity + OpenBot** | **All 5** | Manual | Partial | Partial |
| **Dry-run default** + unified `diff` | **Yes** | No | Rare | No |
| **Secret Guard** blocks plaintext API keys | **Yes** | No | No | Cloud-stored |
| Preserves **`LOCAL.md`** overrides & user notes | **Yes** | Easy to clobber | Rare | N/A |
| **Zero dependencies** (100% Python stdlib, offline) | **Yes** | Yes | Node/heavy deps | Requires cloud |

### Built-in Safety Guarantees

1. **Dry-run by default** — `skill-sync sync` never modifies disk until you pass `--apply`.
2. **Secret Guard** — Blocks syncing plaintext API keys (`sk-...`, `ghp_...`, `AIza...`, private keys, or literal sensitive env values) and enforces `${ENV_VAR}` references.
3. **Non-destructive merges** — Preserves existing keys in `~/.claude.json`, unrelated tables in `~/.codex/config.toml`, and personal notes outside `<!-- skill-sync:memory:start/end -->` markers in `CLAUDE.md` / `AGENTS.md` / `GEMINI.md`.
4. **`LOCAL.md` immunity** — Per-machine or per-repo `LOCAL.md` overrides and `outputs/` / `state/` folders are never copied, overwritten, or deleted by `--prune`.
5. **Copy & Symlink modes** — Safe `--mode copy` by default with SHA-256 drift detection, or `--mode symlink` (with automatic safe copy fallback on Windows without symlink privileges).

---

## CLI Reference

```bash
skill-sync init                                         # Bootstrap canonical .agents/ layout + skill-sync.toml
skill-sync sync                                         # Dry-run preview across all 5 harnesses
skill-sync sync --apply                                 # Write changes (copy mode)
skill-sync sync --apply --mode symlink                  # Symlink skills (Windows-safe fallback)
skill-sync sync --apply --prune                         # Remove stale files inside synced skills (keeps LOCAL.md)
skill-sync sync --harnesses claude,codex,openbot --apply
skill-sync sync --layers skills,mcp --project ./my-app --apply
skill-sync sync --openbot-dir ./examples/my-tenant --apply
skill-sync status                                       # Fast SHA-256 drift table
skill-sync diff                                         # Unified diff for every pending change
skill-sync doctor                                       # Detect harnesses, run lint, check secrets & parity
skill-sync lint                                         # Validate SKILL.md frontmatter, naming & secrets
skill-sync list                                         # Inventory canonical skills, MCP servers & memory
```

Every command supports **`--json`** for CI pipelines, pre-commit hooks, and autonomous agent workflows.

---

## Canonical Directory Layout

```text
your-dotfiles-or-repo/
├── skill-sync.toml                 # Optional defaults (harnesses, layers, mode)
└── .agents/
    ├── skills/
    │   └── code-review/
    │       ├── SKILL.md            # YAML frontmatter (name, description, tools) + instructions
    │       ├── references/         # Synced alongside SKILL.md
    │       ├── LOCAL.md            # Never synced, never overwritten
    │       └── outputs/            # Local scratch — never synced
    ├── mcp.json                    # Canonical MCP servers using ${ENV_VAR} placeholders
    └── memory/
        └── MEMORY.md               # Shared engineering rules & persistent context
```

See a complete working bundle in [examples/starter-kit/](./examples/starter-kit/).

---

## Use `skill-sync` as an Agent Skill

This repository ships its own [`skills/skill-sync/SKILL.md`](./skills/skill-sync/SKILL.md), so Claude Code, Codex, Cursor, Antigravity, and OpenBot can safely run `skill-sync doctor --json`, inspect diffs, and keep your environment synchronized on demand.

---

## Documentation

- [Harness Path & Schema Matrix](./docs/HARNESSES.md)
- [Architecture & Transpiler Design](./docs/ARCHITECTURE.md)
- [Security Model & Secret Guard](./docs/SECURITY.md)
- [Changelog](./CHANGELOG.md)
- [Contributing](./CONTRIBUTING.md)

---

## Development

```bash
git clone https://github.com/beydah/skill-sync.git
cd skill-sync
pip install -e ".[dev]"
pytest -v
```

---

## License

MIT License — see [LICENSE](./LICENSE).

<div align="center">
  <sub>If <code>skill-sync</code> saved you from copying <code>SKILL.md</code> and <code>mcp.json</code> across tools, a ⭐ star helps other builders find it.</sub>
</div>
