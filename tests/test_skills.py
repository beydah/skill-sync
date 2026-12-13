"""Tests for skills discovery, transpilation, LOCAL.md protection, and pruning."""

from __future__ import annotations

from pathlib import Path

from skill_sync.config import SyncConfig
from skill_sync.engine import apply_plan, build_plan


def test_sync_skills_to_all_five_harnesses(source_repo: Path, fake_home: Path) -> None:
    cfg = SyncConfig(source_root=source_repo, home=fake_home, layers=("skills",), apply=True)
    plan = build_plan(cfg)
    assert not plan.errors
    assert plan.skills_found == 1

    res = apply_plan(plan)
    assert res["status"] == "applied"

    # Claude, Codex, Cursor, Antigravity, OpenBot native skill copies
    for rel_path in (
        ".claude/skills/code-review/SKILL.md",
        ".claude/skills/code-review/references/checklist.md",
        ".codex/skills/code-review/SKILL.md",
        ".cursor/skills/code-review/SKILL.md",
        ".gemini/antigravity/skills/code-review/SKILL.md",
        ".openbot/skills/code-review/SKILL.md",
    ):
        assert (fake_home / rel_path).is_file(), f"missing {rel_path}"

    # LOCAL.md and outputs/ must NEVER be copied
    assert not (fake_home / ".claude/skills/code-review/LOCAL.md").exists()
    assert not (fake_home / ".claude/skills/code-review/outputs/scratch.txt").exists()

    # Cursor .mdc transpilation
    mdc = fake_home / ".cursor/rules/skill-code-review.mdc"
    assert mdc.is_file()
    mdc_text = mdc.read_text(encoding="utf-8")
    assert "alwaysApply: false" in mdc_text
    assert "Check edge cases" in mdc_text

    # OpenBot (openbot.run) skills.yaml compilation
    ob_yaml = fake_home / ".openbot/skills.yaml"
    assert ob_yaml.is_file()
    ob_text = ob_yaml.read_text(encoding="utf-8")
    assert "slug: code-review" in ob_text
    assert '"github/get_pull_request"' in ob_text
    assert "instructions: |-" in ob_text

    # Second run is 100% idempotent (zero pending changes)
    plan2 = build_plan(cfg)
    assert not plan2.actions
    assert plan2.in_sync > 0


def test_prune_removes_stale_files_but_preserves_local_md(source_repo: Path, fake_home: Path) -> None:
    cfg = SyncConfig(source_root=source_repo, home=fake_home, harnesses=("claude",), layers=("skills",), apply=True)
    apply_plan(build_plan(cfg))

    target_dir = fake_home / ".claude/skills/code-review"
    stale_file = target_dir / "obsolete.md"
    stale_file.write_text("old", encoding="utf-8")
    local_override = target_dir / "LOCAL.md"
    local_override.write_text("# Keep me forever\n", encoding="utf-8")

    prune_cfg = SyncConfig(
        source_root=source_repo,
        home=fake_home,
        harnesses=("claude",),
        layers=("skills",),
        apply=True,
        prune=True,
    )
    plan = build_plan(prune_cfg)
    assert any(a.kind == "prune" and a.dst == stale_file for a in plan.actions)
    assert not any(a.dst == local_override for a in plan.actions)

    res = apply_plan(plan)
    assert res["pruned"] == 1
    assert not stale_file.exists()
    assert local_override.read_text(encoding="utf-8") == "# Keep me forever\n"
