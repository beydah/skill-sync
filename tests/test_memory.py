"""Tests for managed shared memory syncing across all 10 harnesses + shared-path coalescing."""

from __future__ import annotations

from pathlib import Path

from skill_sync.config import SyncConfig
from skill_sync.engine import apply_plan, build_plan


def test_memory_sync_preserves_notes_and_coalesces_shared_targets(source_repo: Path, fake_home: Path) -> None:
    (fake_home / ".claude").mkdir(parents=True)
    claude_md = fake_home / ".claude/CLAUDE.md"
    claude_md.write_text("# My Personal Claude Notes\n\nKeep responses terse.\n", encoding="utf-8")

    cfg = SyncConfig(source_root=source_repo, home=fake_home, layers=("memory",), apply=True)
    plan = build_plan(cfg)

    # antigravity + gemini both target ~/.gemini/GEMINI.md -> coalesced into ONE action!
    gemini_actions = [a for a in plan.actions if a.dst == fake_home / ".gemini/GEMINI.md"]
    assert len(gemini_actions) == 1
    assert gemini_actions[0].harness == "antigravity+gemini"

    res = apply_plan(plan)
    assert res["status"] == "applied"

    updated = claude_md.read_text(encoding="utf-8")
    assert "# My Personal Claude Notes" in updated
    assert "Keep responses terse." in updated
    assert "Always run tests before commit." in updated

    # Verify all 10 harnesses received shared memory
    for rel_path, expected in (
        (".codex/AGENTS.md", "Always run tests before commit."),
        (".cursor/rules/shared-memory.mdc", "alwaysApply: true"),
        (".gemini/GEMINI.md", "Always run tests before commit."),
        (".openbot/memory.md", "Always run tests before commit."),
        (".copilot/copilot-instructions.md", "Always run tests before commit."),
        (".codeium/windsurf/memories/global_rules.md", "Always run tests before commit."),
        (".config/opencode/AGENTS.md", "Always run tests before commit."),
        (".cline/rules/shared-memory.md", "Always run tests before commit."),
    ):
        assert expected in (fake_home / rel_path).read_text(encoding="utf-8"), f"missing in {rel_path}"

    # Updating canonical memory replaces ONLY the managed block
    (source_repo / ".agents/memory/MEMORY.md").write_text("# Shared Rules\n\n- Updated rule v2.\n", encoding="utf-8")
    apply_plan(build_plan(cfg))
    updated2 = claude_md.read_text(encoding="utf-8")
    assert "# My Personal Claude Notes" in updated2
    assert "Updated rule v2." in updated2
    assert "Always run tests before commit." not in updated2


def test_project_scope_coalesces_codex_and_opencode_agents_md(source_repo: Path, fake_home: Path, tmp_path: Path) -> None:
    proj = tmp_path / "workspace"
    proj.mkdir()
    cfg = SyncConfig(
        source_root=source_repo,
        home=fake_home,
        project_dir=proj,
        harnesses=("codex", "opencode", "windsurf", "copilot", "cline"),
        layers=("memory",),
        apply=True,
    )
    plan = build_plan(cfg)
    agents_actions = [a for a in plan.actions if a.dst == proj / "AGENTS.md"]
    assert len(agents_actions) == 1
    assert agents_actions[0].harness == "codex+opencode"

    apply_plan(plan)
    assert "trigger: always_on" in (proj / ".windsurf/rules/shared-memory.md").read_text(encoding="utf-8")
    assert "Always run tests before commit." in (proj / ".github/copilot-instructions.md").read_text(encoding="utf-8")
    assert "Always run tests before commit." in (proj / ".clinerules/shared-memory.md").read_text(encoding="utf-8")
