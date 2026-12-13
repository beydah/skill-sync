---
name: skill-sync
description: Synchronize canonical skills, MCP servers, and shared memory across Claude Code, Codex, Cursor, Antigravity, and OpenBot with dry-run previews, SHA-256 drift detection, and secret hygiene checks.
tools:
  - shell/exec
---

# skill-sync

Use `skill-sync` whenever the user wants to keep AI agent skills (`SKILL.md`), MCP tool configurations, and shared memory/rules synchronized across multiple coding harnesses from a single canonical `.agents/` directory.

## Standard Workflow

1. **Inspect before writing (dry-run default):**
   ```bash
   skill-sync doctor --json
   skill-sync sync --json
   ```
2. **Review diffs if drift is detected:**
   ```bash
   skill-sync diff
   ```
3. **Apply only after reviewing pending changes:**
   ```bash
   skill-sync sync --apply
   ```
4. **Verify parity:**
   ```bash
   skill-sync status --json
   ```

## Safety Rules

- Never pass `--allow-literals` to bypass the secret guard; replace hardcoded API keys with `${ENV_VAR}` placeholders instead.
- Never delete or overwrite `LOCAL.md` overrides (`--prune` automatically preserves them).
- Pass `--project <dir>` when syncing repository-scoped configs rather than global `$HOME` configs.
- Pass `--openbot-dir <dir>` when targeting a specific OpenBot (`openbot.run`) tenant package directory.
