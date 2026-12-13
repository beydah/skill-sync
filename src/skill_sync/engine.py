"""Core sync planner, applier, drift analyzer, and workspace bootstrapper."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from skill_sync.config import PROTECTED_FILENAMES, SKIP_DIRS, SyncConfig
from skill_sync.harnesses import HarnessPaths, resolve_harness
from skill_sync.hash_util import sha256_file, sha256_text, unified_diff_text
from skill_sync.mcp import (
    load_canonical_mcp,
    merge_codex_toml_mcp,
    merge_json_mcp,
    render_openbot_mcp_json,
)
from skill_sync.memory import (
    load_canonical_memory,
    merge_marked_markdown,
    render_cursor_memory_mdc,
)
from skill_sync.security import has_symlink_in_hierarchy
from skill_sync.skills import (
    SkillSpec,
    discover_skills,
    lint_skills,
    render_cursor_mdc,
    render_openbot_skills_yaml,
)


@dataclass(slots=True)
class SyncAction:
    """Single planned filesystem operation."""

    layer: str  # "skills", "mcp", "memory"
    harness: str
    kind: str  # "create", "update", "symlink", "prune"
    dst: Path
    src: Path | None = None
    content: str | None = None
    diff: str = ""
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "layer": self.layer,
            "harness": self.harness,
            "kind": self.kind,
            "dst": str(self.dst),
            "src": str(self.src) if self.src else None,
            "note": self.note,
        }


@dataclass(slots=True)
class SyncPlan:
    """Computed sync plan across all selected harnesses and layers."""

    actions: list[SyncAction] = field(default_factory=list)
    in_sync: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    harnesses: list[str] = field(default_factory=list)
    layers: list[str] = field(default_factory=list)
    skills_found: int = 0
    mcp_servers_found: int = 0
    memory_found: bool = False


def _same_path(a: Path, b: Path) -> bool:
    try:
        return a.resolve() == b.resolve()
    except OSError:
        return False


def _plan_text_write(
    plan: SyncPlan,
    *,
    layer: str,
    harness: str,
    dst: Path,
    desired_text: str,
    note: str = "",
) -> None:
    if dst.is_symlink():
        plan.errors.append(f"{harness}: refusing to write through symlink {dst}")
        return
    if dst.exists() and not dst.is_file():
        plan.errors.append(f"{harness}: destination is not a regular file: {dst}")
        return
    if dst.is_file():
        existing = dst.read_text(encoding="utf-8", errors="replace")
        if sha256_text(existing) == sha256_text(desired_text):
            plan.in_sync += 1
            return
        plan.actions.append(
            SyncAction(
                layer=layer,
                harness=harness,
                kind="update",
                dst=dst,
                content=desired_text,
                diff=unified_diff_text(existing, desired_text, from_label=str(dst), to_label="canonical"),
                note=note,
            )
        )
    else:
        plan.actions.append(
            SyncAction(
                layer=layer,
                harness=harness,
                kind="create",
                dst=dst,
                content=desired_text,
                diff=unified_diff_text("", desired_text, from_label="/dev/null", to_label=str(dst)),
                note=note,
            )
        )


def _plan_skill_dir_sync(
    plan: SyncPlan,
    cfg: SyncConfig,
    harness: HarnessPaths,
    specs: list[SkillSpec],
) -> None:
    if _same_path(cfg.skills_dir, harness.skills_dir):
        plan.in_sync += sum(len(s.files) for s in specs)
        return

    for spec in specs:
        for rel in spec.files:
            src_file = spec.root / rel
            dst_file = harness.skills_dir / spec.slug / rel
            if cfg.mode == "copy":
                if has_symlink_in_hierarchy(dst_file, stop_at=harness.skills_dir):
                    plan.errors.append(f"{harness.id}/{spec.slug}: refusing symlinked target {dst_file}")
                    continue
                if dst_file.exists() and not dst_file.is_file():
                    plan.errors.append(f"{harness.id}/{spec.slug}: destination is not a file: {dst_file}")
                    continue
                if dst_file.is_file() and sha256_file(src_file) == sha256_file(dst_file):
                    plan.in_sync += 1
                    continue
                diff_txt = ""
                try:
                    desired_txt = src_file.read_text(encoding="utf-8")
                    existing_txt = dst_file.read_text(encoding="utf-8") if dst_file.is_file() else ""
                    diff_txt = unified_diff_text(existing_txt, desired_txt, from_label=str(dst_file), to_label=str(src_file))
                except UnicodeDecodeError:
                    diff_txt = "(binary file changed)\n"
                plan.actions.append(
                    SyncAction(
                        layer="skills",
                        harness=harness.id,
                        kind="update" if dst_file.is_file() else "create",
                        dst=dst_file,
                        src=src_file,
                        diff=diff_txt,
                        note=f"skill:{spec.slug}",
                    )
                )
            else:  # symlink mode
                if dst_file.is_symlink():
                    try:
                        if dst_file.resolve() == src_file.resolve():
                            plan.in_sync += 1
                            continue
                    except OSError:
                        pass
                plan.actions.append(
                    SyncAction(
                        layer="skills",
                        harness=harness.id,
                        kind="symlink",
                        dst=dst_file,
                        src=src_file,
                        note=f"skill:{spec.slug}",
                    )
                )

        # Prune stale files inside synced skill directory (never LOCAL.md or outputs/state)
        if cfg.prune:
            target_skill_dir = harness.skills_dir / spec.slug
            if target_skill_dir.is_dir() and not target_skill_dir.is_symlink():
                keep = {rel.as_posix() for rel in spec.files}
                for existing in sorted(target_skill_dir.rglob("*")):
                    rel = existing.relative_to(target_skill_dir)
                    if not existing.is_file() and not existing.is_symlink():
                        continue
                    if rel.name in PROTECTED_FILENAMES:
                        continue
                    if set(rel.parts[:-1]) & SKIP_DIRS:
                        continue
                    if rel.as_posix() not in keep:
                        plan.actions.append(
                            SyncAction(
                                layer="skills",
                                harness=harness.id,
                                kind="prune",
                                dst=existing,
                                note=f"stale in skill:{spec.slug}",
                            )
                        )


def build_plan(cfg: SyncConfig) -> SyncPlan:
    """Compute a complete dry-run sync plan across all requested layers and harnesses."""
    plan = SyncPlan(harnesses=list(cfg.harnesses), layers=list(cfg.layers))
    targets: list[HarnessPaths] = []
    for hid in cfg.harnesses:
        try:
            targets.append(
                resolve_harness(
                    hid,
                    home=cfg.home,
                    project_dir=cfg.project_dir,
                    openbot_dir=cfg.openbot_dir,
                )
            )
        except ValueError as exc:
            plan.errors.append(str(exc))

    if plan.errors:
        return plan

    # 1. Skills layer
    specs: list[SkillSpec] = []
    if "skills" in cfg.layers:
        specs, skill_errs = discover_skills(cfg.skills_dir, only=cfg.only_skills)
        plan.errors.extend(skill_errs)
        plan.skills_found = len(specs)
        if not specs and not skill_errs:
            plan.warnings.append(f"no skills found under {cfg.skills_dir}")
        for h in targets:
            _plan_skill_dir_sync(plan, cfg, h, specs)
            if h.skills_format == "dir_and_mdc" and h.cursor_rules_dir is not None:
                for spec in specs:
                    mdc_dst = h.cursor_rules_dir / f"skill-{spec.slug}.mdc"
                    _plan_text_write(
                        plan,
                        layer="skills",
                        harness=h.id,
                        dst=mdc_dst,
                        desired_text=render_cursor_mdc(spec),
                        note=f"cursor-mdc:{spec.slug}",
                    )
            if h.skills_format == "openbot_yaml" and h.openbot_skills_yaml is not None and specs:
                _plan_text_write(
                    plan,
                    layer="skills",
                    harness=h.id,
                    dst=h.openbot_skills_yaml,
                    desired_text=render_openbot_skills_yaml(specs),
                    note="openbot skills.yaml",
                )

    # 2. MCP tools layer
    if "mcp" in cfg.layers:
        servers, mcp_errs = load_canonical_mcp(cfg.mcp_file, allow_literals=cfg.allow_literals)
        plan.errors.extend(mcp_errs)
        plan.mcp_servers_found = len(servers)
        if servers:
            for h in targets:
                if _same_path(cfg.mcp_file, h.mcp_file):
                    plan.in_sync += 1
                    continue
                existing = h.mcp_file.read_text(encoding="utf-8", errors="replace") if h.mcp_file.is_file() else None
                if h.mcp_format == "codex_toml":
                    desired = merge_codex_toml_mcp(existing, servers)
                elif h.mcp_format == "openbot_json":
                    desired = render_openbot_mcp_json(servers)
                else:
                    desired = merge_json_mcp(existing, servers)
                _plan_text_write(
                    plan,
                    layer="mcp",
                    harness=h.id,
                    dst=h.mcp_file,
                    desired_text=desired,
                    note=f"mcp ({len(servers)} servers)",
                )

    # 3. Shared memory / rules layer
    if "memory" in cfg.layers:
        mem_text, mem_errs = load_canonical_memory(cfg.memory_file, allow_literals=cfg.allow_literals)
        plan.errors.extend(mem_errs)
        plan.memory_found = mem_text is not None
        if mem_text is not None:
            for h in targets:
                if _same_path(cfg.memory_file, h.memory_file):
                    plan.in_sync += 1
                    continue
                if h.id == "cursor":
                    desired = render_cursor_memory_mdc(mem_text)
                else:
                    existing = (
                        h.memory_file.read_text(encoding="utf-8", errors="replace")
                        if h.memory_file.is_file()
                        else None
                    )
                    desired = merge_marked_markdown(existing, mem_text)
                _plan_text_write(
                    plan,
                    layer="memory",
                    harness=h.id,
                    dst=h.memory_file,
                    desired_text=desired,
                    note="shared memory block",
                )

    return plan


def apply_plan(plan: SyncPlan) -> dict[str, Any]:
    """Execute all planned filesystem operations safely."""
    if plan.errors:
        return {"status": "fail", "applied": 0, "pruned": 0, "fallback_copies": 0, "errors": plan.errors}

    applied = 0
    pruned = 0
    fallback_copies = 0
    errors: list[str] = []

    for act in plan.actions:
        try:
            if act.kind == "prune":
                if act.dst.is_file() or act.dst.is_symlink():
                    act.dst.unlink()
                    pruned += 1
            elif act.kind == "symlink" and act.src is not None:
                act.dst.parent.mkdir(parents=True, exist_ok=True)
                if act.dst.is_symlink() or act.dst.exists():
                    act.dst.unlink()
                try:
                    os.symlink(act.src.resolve(), act.dst)
                except OSError:
                    # Windows without Developer Mode / elevated symlink privilege: fall back safely to copy.
                    shutil.copy2(act.src, act.dst)
                    fallback_copies += 1
                applied += 1
            elif act.content is not None:
                act.dst.parent.mkdir(parents=True, exist_ok=True)
                act.dst.write_text(act.content, encoding="utf-8", newline="\n")
                applied += 1
            elif act.src is not None:
                act.dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(act.src, act.dst)
                applied += 1
        except OSError as exc:
            errors.append(f"{act.dst}: {exc}")

    return {
        "status": "fail" if errors else "applied",
        "applied": applied,
        "pruned": pruned,
        "fallback_copies": fallback_copies,
        "errors": errors,
    }


def run_doctor(cfg: SyncConfig) -> dict[str, Any]:
    """Run full diagnostic report: harness detection, lint, secrets, and drift count."""
    detected: list[dict[str, Any]] = []
    for hid in cfg.harnesses:
        hp = resolve_harness(hid, home=cfg.home, project_dir=cfg.project_dir, openbot_dir=cfg.openbot_dir)
        detected.append(
            {
                "id": hp.id,
                "name": hp.display_name,
                "installed": hp.detect_dir.exists(),
                "skills_dir": str(hp.skills_dir),
                "mcp_file": str(hp.mcp_file),
                "memory_file": str(hp.memory_file),
            }
        )

    lint = lint_skills(cfg.skills_dir)
    plan = build_plan(cfg)

    status = "pass"
    if plan.errors or lint["status"] == "fail":
        status = "fail"
    elif plan.actions or lint["status"] == "warn":
        status = "warn"

    return {
        "status": status,
        "source_root": str(cfg.source_root),
        "harnesses": detected,
        "skills_found": plan.skills_found,
        "mcp_servers_found": plan.mcp_servers_found,
        "memory_found": plan.memory_found,
        "in_sync": plan.in_sync,
        "drifted": len(plan.actions),
        "lint": lint,
        "errors": plan.errors,
        "warnings": plan.warnings,
    }


def init_workspace(root: Path) -> dict[str, Any]:
    """Bootstrap a clean canonical `.agents/` workspace without overwriting existing files."""
    created: list[str] = []
    skipped: list[str] = []

    files: dict[Path, str] = {
        root / "skill-sync.toml": (
            "# skill-sync configuration\n"
            'harnesses = ["claude", "codex", "cursor", "antigravity", "openbot"]\n'
            'layers = ["skills", "mcp", "memory"]\n'
            'mode = "copy"\n'
        ),
        root / ".agents" / "skills" / "code-review" / "SKILL.md": (
            "---\n"
            "name: code-review\n"
            "description: Systematic pre-merge code review covering correctness, security, and tests.\n"
            "tools:\n"
            "  - github/get_pull_request\n"
            "  - github/list_pull_request_files\n"
            "---\n\n"
            "# Code Review\n\n"
            "1. Verify edge cases, error handling, and input validation.\n"
            "2. Check for hardcoded secrets, SQL injection, and unsafe shell execution.\n"
            "3. Confirm unit tests cover every changed branch before approving.\n"
        ),
        root / ".agents" / "mcp.json": (
            "{\n"
            '  "mcpServers": {\n'
            '    "github": {\n'
            '      "command": "npx",\n'
            '      "args": ["-y", "@modelcontextprotocol/server-github"],\n'
            '      "env": {\n'
            '        "GITHUB_PERSONAL_ACCESS_TOKEN": "${GITHUB_TOKEN}"\n'
            "      }\n"
            "    }\n"
            "  }\n"
            "}\n"
        ),
        root / ".agents" / "memory" / "MEMORY.md": (
            "# Shared Engineering Memory\n\n"
            "- Prefer small, verifiable diffs with automated tests.\n"
            "- Never commit secrets, tokens, or `.env` values; use `${ENV_VAR}` placeholders.\n"
            "- Keep `LOCAL.md` overrides local to each machine or repository.\n"
        ),
    }

    for path, content in files.items():
        if path.exists():
            skipped.append(str(path))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
            created.append(str(path))

    return {"status": "ok", "created": created, "skipped": skipped}
