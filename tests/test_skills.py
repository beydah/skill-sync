"""Tests for skills discovery, 10-harness transpilation, LOCAL.md protection, and pruning."""

from __future__ import annotations

from pathlib import Path

from skill_sync.config import DEFAULT_HARNESSES, SyncConfig
from skill_sync.engine import apply_plan, build_plan


def test_sync_skills_to_all_ten_harnesses(source_repo: Path, fake_home: Path) -> None:
    assert len(DEFAULT_HARNESSES) == 10
    cfg = SyncConfig(source_root=source_repo, home=fake_home, layers=("skills",), apply=True)
    plan = build_plan(cfg)
    assert not plan.errors
    assert plan.skills_found == 1
    assert len(plan.harnesses) == 10

    res = apply_plan(plan)
    assert res["status"] == "applied"

    # All 10 harnesses native skill copies
    for rel_path in (
        ".claude/skills/code-review/SKILL.md",
        ".claude/skills/code-review/references/checklist.md",
        ".codex/skills/code-review/SKILL.md",
        ".cursor/skills/code-review/SKILL.md",
        ".gemini/antigravity/skills/code-review/SKILL.md",
        ".openbot/skills/code-review/SKILL.md",
        ".copilot/skills/code-review/SKILL.md",
        ".codeium/windsurf/skills/code-review/SKILL.md",
        ".config/opencode/skills/code-review/SKILL.md",
        ".gemini/skills/code-review/SKILL.md",
        ".cline/skills/code-review/SKILL.md",
    ):
        assert (fake_home / rel_path).is_file(), f"missing {rel_path}"

    # LOCAL.md and outputs/ must NEVER be copied
    assert not (fake_home / ".claude/skills/code-review/LOCAL.md").exists()
    assert not (fake_home / ".claude/skills/code-review/outputs/scratch.txt").exists()
    assert not (fake_home / ".copilot/skills/code-review/LOCAL.md").exists()

    # Cursor .mdc transpilation
    mdc = fake_home / ".cursor/rules/skill-code-review.mdc"
    assert mdc.is_file()
    mdc_text = mdc.read_text(encoding="utf-8")
    assert "alwaysApply: false" in mdc_text
    assert "Check edge cases" in mdc_text

    # Windsurf .md rule transpilation with trigger: model_decision
    ws_rule = fake_home / ".codeium/windsurf/rules/skill-code-review.md"
    assert ws_rule.is_file()
    ws_text = ws_rule.read_text(encoding="utf-8")
    assert "trigger: model_decision" in ws_text
    assert "Check edge cases" in ws_text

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


def test_repository_five_file_symmetry_and_docs_assets_layout() -> None:
    repo = Path(__file__).resolve().parents[1]
    core_mods = sorted(
        p.name
        for p in (repo / "src" / "skill_sync").glob("*.py")
        if p.name not in {"__init__.py", "__main__.py"}
    )
    assert core_mods == ["adapters.py", "cli.py", "config.py", "engine.py", "security.py"]

    docs_mds = sorted(p.name for p in (repo / "docs").glob("*.md"))
    assert len(docs_mds) == 5
    assert all(name[:-3].isupper() for name in docs_mds)
    assert (repo / "docs" / "assets" / "banner.svg").is_file()
    assert (repo / "docs" / "assets" / "demo.svg").is_file()
    assert (repo / "docs" / "assets" / "social-preview.png").is_file()
    assert not (repo / "assets").exists()
    assert not (repo / ".github" / "ISSUE_TEMPLATE").exists()

    main_tests = sorted(p.name for p in (repo / "tests").glob("test_*.py"))
    assert len(main_tests) == 5

    kit = repo / "skills" / "skill-sync"
    assert (kit / "SKILL.md").is_file()
    assert len(list((kit / "tools").glob("*.py"))) == 5
    assert len(list((kit / "tests").glob("test_*.py"))) == 5
    assert len([p for p in (kit / "examples").iterdir() if p.is_file()]) == 5
    assert len([p for p in (kit / "references").iterdir() if p.is_file()]) == 5
