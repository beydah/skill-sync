<div align="center">

<img src="./assets/banner.svg" alt="skill-sync v1.0 — One canonical source. Ten AI harnesses." width="100%" />

<br />

[![Harnesses: 10](https://img.shields.io/badge/harnesses-10%20supported-38bdf8?style=flat-square)](#supported-harnesses-10)
[![Agent Skills: v1](https://img.shields.io/badge/agentskills.io-compliant-22c55e?style=flat-square)](#why-skill-sync)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Dependencies: 0](https://img.shields.io/badge/dependencies-0-10b981?style=flat-square)](#why-skill-sync)
[![License: MIT](https://img.shields.io/badge/license-MIT-eab308?style=flat-square)](../LICENSE)
[![Release](https://img.shields.io/github/v/release/beydah/skill-sync?style=flat-square)](https://github.com/beydah/skill-sync/releases)

<p>
  <strong>One canonical <code>.agents/</code> source. Ten AI coding harnesses. Zero drift.</strong><br />
  Sync <strong>Skills (<code>agentskills.io</code>)</strong>, <strong>MCP Tools</strong> (6 native schemas), and <strong>Shared Memory</strong> across <strong>Claude Code</strong>, <strong>Codex</strong>, <strong>Cursor</strong>, <strong>Antigravity</strong>, <strong>OpenBot</strong>, <strong>GitHub Copilot</strong>, <strong>Windsurf</strong>, <strong>OpenCode</strong>, <strong>Gemini CLI</strong>, and <strong>Cline</strong>.
</p>

<p>
  <a href="#set-up-with-an-ai-agent">AI Agent Prompt</a> &nbsp;·&nbsp;
  <a href="#quickstart">Quickstart</a> &nbsp;·&nbsp;
  <a href="#supported-harnesses-10">10 Harnesses</a> &nbsp;·&nbsp;
  <a href="#why-skill-sync">Why skill-sync</a> &nbsp;·&nbsp;
  <a href="#documentation">Docs</a>
</p>

</div>

---

<div align="center">
  <img src="./assets/demo.svg" alt="skill-sync v1.0 terminal demo" width="100%" />
</div>

---

## Set up with an AI Agent

Paste this prompt into **Claude Code**, **Codex**, **Cursor**, **Antigravity**, **GitHub Copilot**, **Windsurf**, **OpenCode**, **Gemini CLI**, **Cline**, or **OpenBot** — your agent will install `skill-sync`, optionally `pull` your existing setup, preview diffs in dry-run mode, and verify zero drift:

```text
Inspect https://github.com/beydah/skill-sync and set up skill-sync v1.0 for my environment:
1. Install cleanly via `uv tool install git+https://github.com/beydah/skill-sync.git` (or `pipx` / `pip`).
2. Run `skill-sync doctor --json` to detect which of the 10 supported harnesses (Claude Code, Codex, Cursor, Antigravity, OpenBot, GitHub Copilot, Windsurf, OpenCode, Gemini CLI, Cline) are installed on this machine.
3. If I do not yet have a canonical `.agents/` directory, either initialize one with `skill-sync init` or reverse-import my existing setup via `skill-sync pull --from <harness>` (dry-run first, keeping `${ENV_VAR}` placeholders — never plaintext keys).
4. Run `skill-sync sync --harnesses installed` (dry-run) and show me the exact pending changes before applying with `skill-sync sync --harnesses installed --apply --lock`.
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
skill-sync init                                      # Bootstrap .agents/{skills, mcp.json, memory/MEMORY.md}
skill-sync pull --from claude --apply                # Or reverse-import from an existing harness
skill-sync sync --harnesses installed                # Dry-run preview for detected harnesses (default: all 10)
skill-sync sync --harnesses installed --apply --lock # Apply + write deterministic skill-sync.lock.json
skill-sync status --strict                           # Exit 2 on drift — plug directly into CI
skill-sync doctor                                    # 10-harness detection, agentskills.io lint, secrets & parity
```

---

## Architecture Flow

```mermaid
flowchart LR
    S[".agents/ Canonical Source<br/>skills/ · mcp.json · MEMORY.md"] --> G["Security & Lint Guard<br/>CWE-312 · agentskills.io · Symlinks"]
    G --> P["Pure Planner & Coalescer<br/>SHA-256 Diff · Shared-Path Merge"]
    P --> T1["CLI Agents<br/>Claude · Codex · OpenCode · Gemini CLI"]
    P --> T2["AI IDEs & Extensions<br/>Cursor · Windsurf · Copilot · Antigravity · Cline"]
    P --> T3["Autonomous Tenant<br/>OpenBot (skills.yaml + mcp-servers.json)"]
    T1 -. "skill-sync pull --from" .-> S
```

---

## Supported Harnesses (10)

| # | Harness | Skills | MCP Tools (Native Schema) | Shared Memory / Rules |
| :-: | :--- | :--- | :--- | :--- |
| 01 | **Claude Code** (`claude`) | `~/.claude/skills/` | `~/.claude.json` / `.mcp.json` (`mcpServers`) | `CLAUDE.md` |
| 02 | **OpenAI Codex** (`codex`) | `~/.codex/skills/` | `config.toml` (managed `[mcp_servers.*]`) | `AGENTS.md` |
| 03 | **Cursor** (`cursor`) | `.cursor/skills/` + `rules/*.mdc` | `.cursor/mcp.json` (`mcpServers`) | `rules/shared-memory.mdc` |
| 04 | **Google Antigravity** (`antigravity`) | `.gemini/antigravity/skills/` | `mcp_config.json` (`mcpServers`) | `GEMINI.md` / `.agents/rules/` |
| 05 | **OpenBot** (`openbot`) | `.openbot/skills/` + **`skills.yaml`** | `mcp-servers.json` (`servers[]`) | `memory.md` |
| 06 | **GitHub Copilot** (`copilot`) | `.copilot/skills/` / `.github/skills/` | `.vscode/mcp.json` (**`servers`** key) | `copilot-instructions.md` |
| 07 | **Windsurf** (`windsurf`) | `.windsurf/skills/` + `rules/*.md` | `mcp_config.json` (**`serverUrl`** map) | `global_rules.md` / `rules/shared-memory.md` |
| 08 | **OpenCode** (`opencode`) | `.opencode/skills/` | `opencode.json` (**`mcp`** `local`/`remote`) | `AGENTS.md` |
| 09 | **Gemini CLI** (`gemini`) | `.gemini/skills/` | `.gemini/settings.json` (`mcpServers`) | `GEMINI.md` |
| 10 | **Cline** (`cline`) | `.cline/skills/` | `cline_mcp_settings.json` (`mcpServers`) | `.clinerules/shared-memory.md` |

> **Shared-path coalescing:** When multiple harnesses target the same file (e.g., `codex+opencode` → `<project>/AGENTS.md` or `antigravity+gemini` → `~/.gemini/GEMINI.md`), `skill-sync` automatically merges them into a single atomic write. Full global & `--project` matrix in [docs/HARNESSES.md](./HARNESSES.md).

---

## Why `skill-sync`?

| Capability | `skill-sync` | Manual Dotfiles | Rules-Only Syncers | Hosted Memory SaaS |
| :--- | :---: | :---: | :---: | :---: |
| **Skills + MCP Tools + Memory** in one tool | **Yes** | Manual | Rules only | Memory only |
| **Top 10 harnesses** with **6 native MCP transpilers** | **Yes** | Manual | Partial | Partial |
| **Reverse `pull --from <harness>`** bootstrap | **Yes** | No | Rare | No |
| **Auto-detect (`--harnesses installed`)** + shared-path coalescing | **Yes** | No | Rare | No |
| **CWE-312 Secret Guard** + **`agentskills.io`** spec lint | **Yes** | No | No | Cloud-stored |
| **CI drift gate (`status --strict`)** + **`--lock`** SHA-256 lockfile | **Yes** | No | Rare | No |
| **Zero dependencies** (100% Python 3.10+ stdlib) | **Yes** | Yes | Heavy runtime | Cloud required |

---

## CLI Reference & Layout

<details>
<summary><strong>All CLI commands (click to expand)</strong></summary>

```bash
skill-sync init                                                # Bootstrap canonical .agents/ + skill-sync.toml
skill-sync pull --from opencode                                # Dry-run reverse import from any of the 10 harnesses
skill-sync pull --from opencode --apply                        # Import skills, MCP & memory into .agents/
skill-sync sync                                                # Dry-run preview across all 10 harnesses
skill-sync sync --harnesses installed --apply --lock           # Sync only detected harnesses + write skill-sync.lock.json
skill-sync sync --harnesses all --apply --mode symlink         # Symlink mode (auto copy fallback on Windows)
skill-sync sync --harnesses claude,copilot,windsurf --apply    # Sync specific harnesses (or aliases: github-copilot, gemini-cli)
skill-sync sync --layers skills,mcp --project . --apply --prune # Project-scoped sync + stale cleanup (preserves LOCAL.md)
skill-sync status --strict --json                              # Exit 2 on drift (CI gate) + machine-readable JSON
skill-sync diff                                                # Unified diff of every pending change
skill-sync doctor                                              # 10-harness detection + agentskills.io lint + secrets + parity
skill-sync lint                                                # Validate SKILL.md against agentskills.io spec & secret hygiene
skill-sync list                                                # Inventory canonical skills, MCP servers & memory
```

</details>

<details>
<summary><strong>Built-in 5×5 Agent Skill Kit & 5-Module Core (click to expand)</strong></summary>

Strict 5-file architectural symmetry across core modules (`src/skill_sync/`), documentation (`docs/`), main test suites (`tests/`), and the drop-in skill kit at [`skills/skill-sync/`](../skills/skill-sync/SKILL.md):

```text
skills/skill-sync/
├── SKILL.md          # Drop-in agentskills.io v1 instructions
├── tools/            # 5 stdlib tools (harness_detect, secret_scan, sync_check, drift_diff, openbot_export)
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
| [docs/README.md](./README.md) | 10-harness overview, Mermaid architecture flow, AI agent prompt & quickstart |
| [docs/HARNESSES.md](./HARNESSES.md) | Complete global & `--project` path matrix + 6 native MCP transpiler formats |
| [docs/ARCHITECTURE.md](./ARCHITECTURE.md) | Transpiler pipeline, shared-path coalescing, lockfile, pull & CWE-312 security model |
| [docs/CHANGELOG.md](./CHANGELOG.md) | Release history (`v1.0.0`, `v0.2.0`, `v0.1.0`) |
| [docs/CONTRIBUTING.md](./CONTRIBUTING.md) | Local development, 5-file symmetry rules, and CI verification matrix |

---

<div align="center">
  <sub>MIT License · 10 AI harnesses · Zero runtime dependencies · Python 3.10+.<br />If <code>skill-sync</code> saved you from juggling 10 agent configs, a ⭐ star helps other builders discover it.</sub>
</div>
