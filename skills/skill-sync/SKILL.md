---
name: skill-sync
description: Synchronize canonical skills, MCP tools, and shared memory across Claude Code, Codex, Cursor, Antigravity, and OpenBot with dry-run previews, SHA-256 drift checks, and secret hygiene.
tools:
  - shell/exec
---

# skill-sync

Keep one canonical `.agents/` source synchronized across **Claude Code**, **OpenAI Codex**, **Cursor**, **Google Antigravity**, and **OpenBot (`openbot.run`)**.

## Workflow

1. Detect installed harnesses and check health:
   ```bash
   python skills/skill-sync/tools/harness_detect.py --json
   python skills/skill-sync/tools/secret_scan.py --source . --json
   ```
2. Preview pending changes (dry-run default — writes nothing):
   ```bash
   python skills/skill-sync/tools/sync_check.py --source . --json
   python skills/skill-sync/tools/drift_diff.py --source . --json
   ```
3. Apply via the main CLI after reviewing diffs:
   ```bash
   skill-sync sync --apply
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
