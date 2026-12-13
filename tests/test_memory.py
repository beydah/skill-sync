"""Tests for managed shared memory block syncing across all 5 harnesses."""

from __future__ import annotations

from pathlib import Path

from skill_sync.config import SyncConfig
from skill_sync.engine import apply_plan, build_plan


def test_memory_sync_preserves_surrounding_user_notes(source_repo: Path, fake_home: Path) -> None:
    (fake_home / ".claude").mkdir(parents=True)
    claude_md = fake_home / ".claude/CLAUDE.md"
    claude_md.write_text("# My Personal Claude Notes\n\nKeep responses terse.\n", encoding="utf-8")

    cfg = SyncConfig(source_root=source_repo, home=fake_home, layers=("memory",), apply=True)
    res = apply_plan(build_plan(cfg))
    assert res["status"] == "applied"

    updated = claude_md.read_text(encoding="utf-8")
    assert "# My Personal Claude Notes" in updated
    assert "Keep responses terse." in updated
    assert "Always run tests before commit." in updated

    # Verify all other 4 harnesses received shared memory
    assert "Always run tests before commit." in (fake_home / ".codex/AGENTS.md").read_text(encoding="utf-8")
    assert "alwaysApply: true" in (fake_home / ".cursor/rules/shared-memory.mdc").read_text(encoding="utf-8")
    assert "Always run tests before commit." in (fake_home / ".gemini/GEMINI.md").read_text(encoding="utf-8")
    assert "Always run tests before commit." in (fake_home / ".openbot/memory.md").read_text(encoding="utf-8")

    # Updating canonical memory replaces ONLY the managed block
    (source_repo / ".agents/memory/MEMORY.md").write_text("# Shared Rules\n\n- Updated rule v2.\n", encoding="utf-8")
    apply_plan(build_plan(cfg))
    updated2 = claude_md.read_text(encoding="utf-8")
    assert "# My Personal Claude Notes" in updated2
    assert "Updated rule v2." in updated2
    assert "Always run tests before commit." not in updated2
