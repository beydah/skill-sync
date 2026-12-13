<div align="center">

<img src="../assets/banner.svg" alt="skill-sync — One source. Five AI harnesses." width="100%" />

<br />

[![Harnesses: 5](https://img.shields.io/badge/harnesses-5%20supported-6366f1?style=flat-square)](#supported-harnesses)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Dependencies: 0](https://img.shields.io/badge/dependencies-0-10b981?style=flat-square)](#why-skill-sync)
[![License: MIT](https://img.shields.io/badge/license-MIT-eab308?style=flat-square)](../LICENSE)
[![Release](https://img.shields.io/github/v/release/beydah/skill-sync?style=flat-square)](https://github.com/beydah/skill-sync/releases)

<p>
  <strong>One canonical <code>.agents/</code> source.</strong><br />
  Sync <strong>Skills</strong>, <strong>MCP Tools</strong>, and <strong>Shared Memory</strong> across <strong>Claude Code</strong>, <strong>Codex</strong>, <strong>Cursor</strong>, <strong>Antigravity</strong>, and <strong>OpenBot</strong>.
</p>

<p>
  <a href="#set-up-with-an-ai-agent">AI Agent Prompt</a> &nbsp;·&nbsp;
  <a href="#quickstart">Quickstart</a> &nbsp;·&nbsp;
  <a href="#supported-harnesses">Harnesses</a> &nbsp;·&nbsp;
  <a href="#why-skill-sync">Why skill-sync</a> &nbsp;·&nbsp;
  <a href="#documentation">Docs</a>
</p>

</div>

---

<div align="center">
  <img src="../assets/demo.svg" alt="skill-sync terminal demo" width="100%" />
</div>

---

## Set up with an AI Agent

Paste this prompt into **Claude Code**, **Codex**, **Cursor**, **Antigravity**, or **OpenBot** — your agent will inspect this repo, install `skill-sync`, preview changes safely in dry-run mode, and verify zero drift:

```text
Inspect https://github.com/beydah/skill-sync and set up skill-sync for my environment:
1. Install it cleanly via `uv tool install git+https://github.com/beydah/skill-sync.git` (or `pipx` / `pip`).
2. Run `skill-sync doctor --json` to detect which of Claude Code, Codex, Cursor, Antigravity, and OpenBot are installed.
3. If I do not yet have a canonical `.agents/` directory, initialize one with `skill-sync init` using `${ENV_VAR}` placeholders (never plaintext API keys).
4. Run `skill-sync sync` (dry-run) and show me the exact pending changes before applying with `skill-sync sync --apply`.
```

---

## Quickstart

```bash
# Run ephemerally with uvx (zero permanent install)
uvx --from git+https://github.com/beydah/skill-sync.git skill-sync --help

# Or install globally
uv tool install git+https://github.com/beydah/skill-sync.git
# pipx install git+https://github.com/beydah/skill-sync.git
# pip install git+https://github.com/beydah/skill-sync.git
```

```bash
skill-sync init          # Create .agents/{skills, mcp.json, memory/MEMORY.md} + skill-sync.toml
skill-sync sync          # Dry-run preview (default — writes nothing)
skill-sync sync --apply  # Compile & sync across all 5 harnesses
skill-sync doctor        # Detect harnesses, check secrets, lint & SHA-256 parity
```

---

## Supported Harnesses

| Harness | Skills | MCP Tools | Shared Memory | Native Transpiler |
| :--- | :--- | :--- | :--- | :--- |
| **Claude Code** | `~/.claude/skills/<slug>/` | `~/.claude.json` / `.mcp.json` | `CLAUDE.md` | Preserves non-MCP keys & user notes |
| **OpenAI Codex** | `~/.codex/skills/<slug>/` | `~/.codex/config.toml` | `AGENTS.md` | Managed `[mcp_servers.*]` TOML block |
| **Cursor** | `.cursor/skills/` + `rules/*.mdc` | `.cursor/mcp.json` | `shared-memory.mdc` | Auto-generates `.mdc` frontmatter |
| **Google Antigravity** | `.gemini/antigravity/skills/` | `mcp_config.json` | `GEMINI.md` | Non-destructive JSON server merge |
| **OpenBot ([openbot.run](https://openbot.run))** | `.openbot/skills/` + **`skills.yaml`** | `mcp-servers.json` | `memory.md` | Compiles OpenBot tenant `skills.yaml` |

> Use `--project <dir>` for repository-scoped sync and `--openbot-dir <dir>` for self-hosted OpenBot tenant packages. Full path matrix in [docs/HARNESSES.md](./HARNESSES.md).

---

## Why `skill-sync`?

| Capability | `skill-sync` | Manual Dotfiles | Rules-Only Syncers | Hosted Memory SaaS |
| :--- | :---: | :---: | :---: | :---: |
| **Skills + MCP Tools + Memory** in one tool | **Yes** | Manual | Rules only | Memory only |
| **All 5 harnesses** incl. **OpenBot (`openbot.run`)** | **Yes** | Manual | Partial | Partial |
| **Dry-run default** + SHA-256 `diff` | **Yes** | No | Rare | No |
| **Secret Guard** blocks plaintext API keys (`${ENV}`) | **Yes** | No | No | Cloud-stored |
| Preserves **`LOCAL.md`** overrides & user notes | **Yes** | Easy to clobber | Rare | N/A |
| **Zero dependencies** (100% Python 3.10+ stdlib) | **Yes** | Yes | Heavy runtime | Cloud required |

---

## CLI Reference & Layout

<details>
<summary><strong>All CLI commands (click to expand)</strong></summary>

```bash
skill-sync init                                          # Bootstrap canonical .agents/ layout
skill-sync sync                                          # Dry-run preview across all 5 harnesses
skill-sync sync --apply                                  # Apply in safe copy mode
skill-sync sync --apply --mode symlink                   # Symlink mode (auto copy fallback on Windows)
skill-sync sync --apply --prune                          # Remove stale synced files (keeps LOCAL.md)
skill-sync sync --harnesses claude,codex,openbot --apply # Sync specific harnesses
skill-sync sync --layers skills,mcp --project . --apply  # Sync specific layers into a repo
skill-sync status --json                                 # Machine-readable SHA-256 drift table
skill-sync diff                                          # Unified diff of every pending change
skill-sync doctor                                        # Installed harnesses + lint + secrets + parity
skill-sync lint                                          # Validate SKILL.md frontmatter & secret hygiene
skill-sync list                                          # Inventory canonical skills, MCPs & memory
```

</details>

<details>
<summary><strong>Built-in 5×5 Agent Skill & Starter Examples (click to expand)</strong></summary>

This repo ships a self-contained agent skill kit at [`skills/skill-sync/`](../skills/skill-sync/SKILL.md):

```text
skills/skill-sync/
├── SKILL.md          # Drop-in agent instructions
├── tools/            # 5 read-only/preview stdlib tools (harness_detect, secret_scan, sync_check, drift_diff, openbot_export)
├── tests/            # 5 matching pytest suites
├── examples/         # 5 ready configs (skill-sync.toml, mcp.json, MEMORY.md, code-review-SKILL.md, openbot-skills.yaml)
├── references/       # 5 concise specs (harness-paths, secret-guard, openbot-schema, cursor-mdc, troubleshooting)
└── outputs/          # Local run output folder (.gitkeep)
```

</details>

---

## Documentation

| Document | Purpose |
| :--- | :--- |
| [docs/README.md](./README.md) | Project overview, AI agent prompt, and quickstart |
| [docs/HARNESSES.md](./HARNESSES.md) | Global & `--project` path matrix for all 5 harnesses |
| [docs/ARCHITECTURE.md](./ARCHITECTURE.md) | Transpiler pipeline, module map, and security model |
| [docs/CHANGELOG.md](./CHANGELOG.md) | Release history |
| [docs/CONTRIBUTING.md](./CONTRIBUTING.md) | Local development, rules, and CI workflow matrix |

---

<div align="center">
  <sub>MIT License · Built with zero dependencies in Python 3.10+. If <code>skill-sync</code> saved you time, a ⭐ star helps other builders discover it.</sub>
</div>
