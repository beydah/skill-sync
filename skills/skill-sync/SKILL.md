---
name: skill-sync
description: Synchronize canonical skills, MCP tools, and shared memory across 10 AI coding harnesses (Claude Code, Codex, Cursor, Antigravity, OpenBot, GitHub Copilot, Windsurf, OpenCode, Gemini CLI, Cline) with dry-run previews, reverse pull, SHA-256 lockfiles, and CWE-312 secret hygiene.
license: MIT
compatibility: Python 3.10+ (zero external runtime dependencies)
tools:
  - shell/exec
---

# skill-sync

Keep one canonical `.agents/` source synchronized across all **10 supported harnesses**: **Claude Code**, **OpenAI Codex**, **Cursor**, **Google Antigravity**, **OpenBot (`openbot.run`)**, **GitHub Copilot**, **Windsurf (Cascade)**, **OpenCode**, **Gemini CLI**, and **Cline**.

## Workflow

1. Detect installed harnesses and audit secrets:
   ```bash
   python skills/skill-sync/tools/harness_detect.py --json
   python skills/skill-sync/tools/secret_scan.py --source . --json
   ```
2. Bootstrap from an existing setup (optional reverse import):
   ```bash
   skill-sync pull --from claude --source .
   skill-sync pull --from claude --source . --apply
   ```
3. Preview pending changes (dry-run default — writes nothing):
   ```bash
   python skills/skill-sync/tools/sync_check.py --source . --json
   python skills/skill-sync/tools/drift_diff.py --source . --json
   ```
4. Apply via the main CLI after reviewing diffs (use `--harnesses installed` to target only detected tools, and `--lock` to write `skill-sync.lock.json`):
   ```bash
   skill-sync sync --harnesses installed --apply --lock
   skill-sync status --strict
   skill-sync doctor
   ```

## Guardrails

- Never bypass the Secret Guard with `--allow-literals`; always use `${ENV_VAR}` placeholders in `mcp.json`.
- Never edit or delete `LOCAL.md` overrides (`--prune` preserves them automatically).
- Keep transient reports inside `outputs/` (never committed).

## Kit Map (5×5)

- **Tools (`tools/`):** `harness_detect.py`, `secret_scan.py`, `sync_check.py`, `drift_diff.py`, `openbot_export.py`
- **Tests (`tests/`):** `test_harness_detect.py`, `test_secret_scan.py`, `test_sync_check.py`, `test_drift_diff.py`, `test_openbot_export.py`
- **Examples (`examples/`):** `skill-sync.toml`, `mcp.json`, `MEMORY.md`, `code-review-SKILL.md`, `openbot-skills.yaml`
- **References (`references/`):** `harness-paths.md`, `secret-guard.md`, `openbot-schema.md`, `cursor-mdc.md`, `troubleshooting.md`
- **Outputs (`outputs/`):** Local run artifacts (git-ignored except `.gitkeep`).
