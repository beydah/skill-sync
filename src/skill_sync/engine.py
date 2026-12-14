"""Core sync planner (10-harness coalescing), applier, lockfile writer, reverse pull, and doctor."""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from skill_sync import __version__
from skill_sync.adapters import (
    SkillSpec,
    discover_skills,
    extract_mcp_from_harness,
    extract_memory_from_harness,
    lint_skills,
    load_canonical_mcp,
    load_canonical_memory,
    merge_codex_toml_mcp,
    merge_json_mcp,
    merge_marked_markdown,
    merge_opencode_mcp,
    merge_vscode_mcp,
    merge_windsurf_mcp,
    render_cursor_mdc,
    render_cursor_memory_mdc,
    render_openbot_mcp_json,
    render_openbot_skills_yaml,
    render_windsurf_memory_md,
    render_windsurf_rule_md,
)
from skill_sync.config import (
    DEFAULT_HARNESSES,
    PROTECTED_FILENAMES,
    SKIP_DIRS,
    HarnessPaths,
    SyncConfig,
    expand_harness_selection,
    resolve_harness,
)
from skill_sync.security import (
    find_plaintext_secrets_in_text,
    has_symlink_in_hierarchy,
    scan_mcp_config_for_secrets,
    sha256_file,
    sha256_text,
    unified_diff_text,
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


def _dst_key(path: Path) -> Path:
    try:
        return path.resolve(strict=False)
    except OSError:
        return path


def _merge_harness_label(existing_label: str, new_harness: str) -> str:
    parts = existing_label.split("+")
    if new_harness not in parts:
        parts.append(new_harness)
    return "+".join(parts)


def _plan_text_write(
    plan: SyncPlan,
    *,
    layer: str,
    harness: str,
    dst: Path,
    desired_text: str,
    note: str = "",
    planned_by_dst: dict[Path, SyncAction],
    in_sync_dsts: set[Path],
) -> None:
    key = _dst_key(dst)
    if key in in_sync_dsts:
        return
    if key in planned_by_dst:
        existing_act = planned_by_dst[key]
        existing_act.harness = _merge_harness_label(existing_act.harness, harness)
        return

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
            in_sync_dsts.add(key)
            return
        act = SyncAction(
            layer=layer,
            harness=harness,
            kind="update",
            dst=dst,
            content=desired_text,
            diff=unified_diff_text(existing, desired_text, from_label=str(dst), to_label="canonical"),
            note=note,
        )
    else:
        act = SyncAction(
            layer=layer,
            harness=harness,
            kind="create",
            dst=dst,
            content=desired_text,
            diff=unified_diff_text("", desired_text, from_label="/dev/null", to_label=str(dst)),
            note=note,
        )
    plan.actions.append(act)
    planned_by_dst[key] = act


def _plan_skill_dir_sync(
    plan: SyncPlan,
    cfg: SyncConfig,
    harness: HarnessPaths,
    specs: list[SkillSpec],
    *,
    planned_by_dst: dict[Path, SyncAction],
    in_sync_dsts: set[Path],
) -> None:
    if _same_path(cfg.skills_dir, harness.skills_dir):
        for spec in specs:
            for rel in spec.files:
                k = _dst_key(harness.skills_dir / spec.slug / rel)
                if k not in in_sync_dsts:
                    in_sync_dsts.add(k)
                    plan.in_sync += 1
        return

    for spec in specs:
        for rel in spec.files:
            src_file = spec.root / rel
            dst_file = harness.skills_dir / spec.slug / rel
            key = _dst_key(dst_file)
            if key in in_sync_dsts:
                continue
            if key in planned_by_dst:
                planned_by_dst[key].harness = _merge_harness_label(planned_by_dst[key].harness, harness.id)
                continue

            if cfg.mode == "copy":
                if has_symlink_in_hierarchy(dst_file, stop_at=harness.skills_dir):
                    plan.errors.append(f"{harness.id}/{spec.slug}: refusing symlinked target {dst_file}")
                    continue
                if dst_file.exists() and not dst_file.is_file():
                    plan.errors.append(f"{harness.id}/{spec.slug}: destination is not a file: {dst_file}")
                    continue
                if dst_file.is_file() and sha256_file(src_file) == sha256_file(dst_file):
                    plan.in_sync += 1
                    in_sync_dsts.add(key)
                    continue
                diff_txt = ""
                try:
                    desired_txt = src_file.read_text(encoding="utf-8")
                    existing_txt = dst_file.read_text(encoding="utf-8") if dst_file.is_file() else ""
                    diff_txt = unified_diff_text(existing_txt, desired_txt, from_label=str(dst_file), to_label=str(src_file))
                except UnicodeDecodeError:
                    diff_txt = "(binary file changed)\n"
                act = SyncAction(
                    layer="skills",
                    harness=harness.id,
                    kind="update" if dst_file.is_file() else "create",
                    dst=dst_file,
                    src=src_file,
                    diff=diff_txt,
                    note=f"skill:{spec.slug}",
                )
                plan.actions.append(act)
                planned_by_dst[key] = act
            else:  # symlink mode
                if dst_file.is_symlink():
                    try:
                        if dst_file.resolve() == src_file.resolve():
                            plan.in_sync += 1
                            in_sync_dsts.add(key)
                            continue
                    except OSError:
                        pass
                act = SyncAction(
                    layer="skills",
                    harness=harness.id,
                    kind="symlink",
                    dst=dst_file,
                    src=src_file,
                    note=f"skill:{spec.slug}",
                )
                plan.actions.append(act)
                planned_by_dst[key] = act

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
                        key = _dst_key(existing)
                        if key in planned_by_dst:
                            continue
                        act = SyncAction(
                            layer="skills",
                            harness=harness.id,
                            kind="prune",
                            dst=existing,
                            note=f"stale in skill:{spec.slug}",
                        )
                        plan.actions.append(act)
                        planned_by_dst[key] = act


def build_plan(cfg: SyncConfig) -> SyncPlan:
    """Compute a complete dry-run sync plan across all requested layers and harnesses."""
    resolved_ids, sel_warnings = expand_harness_selection(
        cfg.harnesses,
        home=cfg.home,
        project_dir=cfg.project_dir,
        openbot_dir=cfg.openbot_dir,
    )
    plan = SyncPlan(harnesses=list(resolved_ids), layers=list(cfg.layers), warnings=list(sel_warnings))
    targets: list[HarnessPaths] = []
    for hid in resolved_ids:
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

    planned_by_dst: dict[Path, SyncAction] = {}
    in_sync_dsts: set[Path] = set()

    # 1. Skills layer
    specs: list[SkillSpec] = []
    if "skills" in cfg.layers:
        specs, skill_errs = discover_skills(cfg.skills_dir, only=cfg.only_skills)
        plan.errors.extend(skill_errs)
        plan.skills_found = len(specs)
        if not specs and not skill_errs:
            plan.warnings.append(f"no skills found under {cfg.skills_dir}")
        for h in targets:
            _plan_skill_dir_sync(
                plan,
                cfg,
                h,
                specs,
                planned_by_dst=planned_by_dst,
                in_sync_dsts=in_sync_dsts,
            )
            if h.skills_format == "dir_and_mdc" and h.rules_dir is not None:
                for spec in specs:
                    mdc_dst = h.rules_dir / f"skill-{spec.slug}.mdc"
                    _plan_text_write(
                        plan,
                        layer="skills",
                        harness=h.id,
                        dst=mdc_dst,
                        desired_text=render_cursor_mdc(spec),
                        note=f"cursor-mdc:{spec.slug}",
                        planned_by_dst=planned_by_dst,
                        in_sync_dsts=in_sync_dsts,
                    )
            if h.skills_format == "dir_and_windsurf" and h.rules_dir is not None:
                for spec in specs:
                    ws_dst = h.rules_dir / f"skill-{spec.slug}.md"
                    _plan_text_write(
                        plan,
                        layer="skills",
                        harness=h.id,
                        dst=ws_dst,
                        desired_text=render_windsurf_rule_md(spec),
                        note=f"windsurf-rule:{spec.slug}",
                        planned_by_dst=planned_by_dst,
                        in_sync_dsts=in_sync_dsts,
                    )
            if h.skills_format == "openbot_yaml" and h.openbot_skills_yaml is not None and specs:
                _plan_text_write(
                    plan,
                    layer="skills",
                    harness=h.id,
                    dst=h.openbot_skills_yaml,
                    desired_text=render_openbot_skills_yaml(specs),
                    note="openbot skills.yaml",
                    planned_by_dst=planned_by_dst,
                    in_sync_dsts=in_sync_dsts,
                )

    # 2. MCP tools layer
    if "mcp" in cfg.layers:
        servers, mcp_errs = load_canonical_mcp(cfg.mcp_file, allow_literals=cfg.allow_literals)
        plan.errors.extend(mcp_errs)
        plan.mcp_servers_found = len(servers)
        if servers:
            for h in targets:
                if _same_path(cfg.mcp_file, h.mcp_file):
                    k = _dst_key(h.mcp_file)
                    if k not in in_sync_dsts:
                        in_sync_dsts.add(k)
                        plan.in_sync += 1
                    continue
                existing = h.mcp_file.read_text(encoding="utf-8", errors="replace") if h.mcp_file.is_file() else None
                if h.mcp_format == "codex_toml":
                    desired = merge_codex_toml_mcp(existing, servers)
                elif h.mcp_format == "openbot_json":
                    desired = render_openbot_mcp_json(servers)
                elif h.mcp_format == "vscode_json":
                    desired = merge_vscode_mcp(existing, servers)
                elif h.mcp_format == "windsurf_json":
                    desired = merge_windsurf_mcp(existing, servers)
                elif h.mcp_format == "opencode_json":
                    desired = merge_opencode_mcp(existing, servers)
                else:
                    desired = merge_json_mcp(existing, servers)
                _plan_text_write(
                    plan,
                    layer="mcp",
                    harness=h.id,
                    dst=h.mcp_file,
                    desired_text=desired,
                    note=f"mcp ({len(servers)} servers)",
                    planned_by_dst=planned_by_dst,
                    in_sync_dsts=in_sync_dsts,
                )

    # 3. Shared memory / rules layer
    if "memory" in cfg.layers:
        mem_text, mem_errs = load_canonical_memory(cfg.memory_file, allow_literals=cfg.allow_literals)
        plan.errors.extend(mem_errs)
        plan.memory_found = mem_text is not None
        if mem_text is not None:
            for h in targets:
                if _same_path(cfg.memory_file, h.memory_file):
                    k = _dst_key(h.memory_file)
                    if k not in in_sync_dsts:
                        in_sync_dsts.add(k)
                        plan.in_sync += 1
                    continue
                if h.id == "cursor":
                    desired = render_cursor_memory_mdc(mem_text)
                elif h.id == "windsurf" and cfg.project_dir is not None:
                    desired = render_windsurf_memory_md(mem_text)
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
                    planned_by_dst=planned_by_dst,
                    in_sync_dsts=in_sync_dsts,
                )

    return plan


def write_lockfile(cfg: SyncConfig, plan: SyncPlan) -> Path:
    """Write deterministic SHA-256 lockfile (`skill-sync.lock.json`) for CI parity auditing."""
    canonical_digests: dict[str, str] = {}
    if "skills" in cfg.layers:
        specs, _ = discover_skills(cfg.skills_dir, only=cfg.only_skills)
        for spec in specs:
            for rel in spec.files:
                canonical_digests[f"skills/{spec.slug}/{rel.as_posix()}"] = sha256_file(spec.root / rel)
    if "mcp" in cfg.layers and cfg.mcp_file.is_file():
        canonical_digests["mcp.json"] = sha256_file(cfg.mcp_file)
    if "memory" in cfg.layers and cfg.memory_file.is_file():
        canonical_digests["MEMORY.md"] = sha256_file(cfg.memory_file)

    payload = {
        "schemaVersion": 1,
        "skillSyncVersion": __version__,
        "mode": cfg.mode,
        "harnesses": list(plan.harnesses),
        "layers": list(plan.layers),
        "canonical": dict(sorted(canonical_digests.items())),
    }
    lock_path = cfg.lockfile_path
    lock_path.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8", newline="\n")
    return lock_path


def apply_plan(plan: SyncPlan, cfg: SyncConfig | None = None) -> dict[str, Any]:
    """Execute all planned filesystem operations safely."""
    if plan.errors:
        return {"status": "fail", "applied": 0, "pruned": 0, "fallback_copies": 0, "lockfile": None, "errors": plan.errors}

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

    lockfile_written: str | None = None
    if not errors and cfg is not None and cfg.lock:
        lockfile_written = str(write_lockfile(cfg, plan))

    return {
        "status": "fail" if errors else "applied",
        "applied": applied,
        "pruned": pruned,
        "fallback_copies": fallback_copies,
        "lockfile": lockfile_written,
        "errors": errors,
    }


def pull_from_harness(cfg: SyncConfig, source_harness: str, *, apply: bool = False) -> dict[str, Any]:
    """Reverse-import skills, MCP servers, and memory from an existing harness into `.agents/`."""
    try:
        hp = resolve_harness(
            source_harness,
            home=cfg.home,
            project_dir=cfg.project_dir,
            openbot_dir=cfg.openbot_dir,
        )
    except ValueError as exc:
        return {"status": "fail", "source_harness": source_harness, "changes": [], "errors": [str(exc)]}

    plan = SyncPlan(harnesses=[hp.id], layers=list(cfg.layers))
    planned_by_dst: dict[Path, SyncAction] = {}
    in_sync_dsts: set[Path] = set()

    # 1. Pull skills from harness skills_dir into canonical .agents/skills/
    if "skills" in cfg.layers and hp.skills_dir.is_dir() and not _same_path(hp.skills_dir, cfg.skills_dir):
        specs, skill_errs = discover_skills(hp.skills_dir, only=cfg.only_skills)
        plan.errors.extend(skill_errs)
        plan.skills_found = len(specs)
        for spec in specs:
            for rel in spec.files:
                src_file = spec.root / rel
                dst_file = cfg.skills_dir / spec.slug / rel
                if not cfg.allow_literals:
                    try:
                        txt = src_file.read_text(encoding="utf-8")
                        hits = find_plaintext_secrets_in_text(txt)
                        if hits:
                            plan.errors.append(
                                f"secret guard blocked skill pull ({spec.slug}/{rel.as_posix()}): matched [{', '.join(hits)}]"
                            )
                            continue
                    except UnicodeDecodeError:
                        pass
                if dst_file.is_file() and sha256_file(src_file) == sha256_file(dst_file):
                    plan.in_sync += 1
                    continue
                act = SyncAction(
                    layer="skills",
                    harness=hp.id,
                    kind="update" if dst_file.is_file() else "create",
                    dst=dst_file,
                    src=src_file,
                    note=f"pull skill:{spec.slug}",
                )
                plan.actions.append(act)

    # 2. Pull MCP servers from harness mcp_file into canonical .agents/mcp.json
    if "mcp" in cfg.layers and hp.mcp_file.is_file() and not _same_path(hp.mcp_file, cfg.mcp_file):
        extracted = extract_mcp_from_harness(hp.mcp_file.read_text(encoding="utf-8", errors="replace"), hp.mcp_format)
        if extracted:
            if not cfg.allow_literals:
                secret_errs = scan_mcp_config_for_secrets(extracted, prefix="mcpServers")
                if secret_errs:
                    plan.errors.extend(f"secret guard blocked MCP pull: {e}" for e in secret_errs)
            if not plan.errors:
                plan.mcp_servers_found = len(extracted)
                existing_mcp = cfg.mcp_file.read_text(encoding="utf-8", errors="replace") if cfg.mcp_file.is_file() else None
                desired_mcp = merge_json_mcp(existing_mcp, extracted, root_key="mcpServers")
                _plan_text_write(
                    plan,
                    layer="mcp",
                    harness=hp.id,
                    dst=cfg.mcp_file,
                    desired_text=desired_mcp,
                    note=f"pull mcp ({len(extracted)} servers)",
                    planned_by_dst=planned_by_dst,
                    in_sync_dsts=in_sync_dsts,
                )

    # 3. Pull memory markdown from harness memory_file into canonical .agents/memory/MEMORY.md
    if "memory" in cfg.layers and hp.memory_file.is_file() and not _same_path(hp.memory_file, cfg.memory_file):
        body = extract_memory_from_harness(hp.memory_file.read_text(encoding="utf-8", errors="replace"))
        if body:
            if not cfg.allow_literals:
                hits = find_plaintext_secrets_in_text(body)
                if hits:
                    plan.errors.append(f"secret guard blocked memory pull ({hp.memory_file}): matched [{', '.join(hits)}]")
            if not plan.errors:
                plan.memory_found = True
                _plan_text_write(
                    plan,
                    layer="memory",
                    harness=hp.id,
                    dst=cfg.memory_file,
                    desired_text=body.rstrip() + "\n",
                    note="pull shared memory",
                    planned_by_dst=planned_by_dst,
                    in_sync_dsts=in_sync_dsts,
                )

    if plan.errors:
        return {
            "status": "fail",
            "source_harness": hp.id,
            "dry_run": not apply,
            "applied": 0,
            "pending": 0,
            "in_sync": plan.in_sync,
            "changes": [],
            "errors": plan.errors,
        }

    if not apply:
        return {
            "status": "dry-run" if plan.actions else "pass",
            "source_harness": hp.id,
            "dry_run": True,
            "applied": 0,
            "pending": len(plan.actions),
            "in_sync": plan.in_sync,
            "changes": [a.to_dict() for a in plan.actions],
            "errors": [],
        }

    res = apply_plan(plan)
    return {
        "status": res["status"],
        "source_harness": hp.id,
        "dry_run": False,
        "applied": res["applied"],
        "pending": 0,
        "in_sync": plan.in_sync,
        "changes": [a.to_dict() for a in plan.actions],
        "errors": res["errors"],
    }


def run_doctor(cfg: SyncConfig) -> dict[str, Any]:
    """Run full diagnostic report: 10-harness detection, agentskills.io lint, secrets, and drift count."""
    resolved_ids, _ = expand_harness_selection(
        cfg.harnesses,
        home=cfg.home,
        project_dir=cfg.project_dir,
        openbot_dir=cfg.openbot_dir,
    )
    inspect_ids = resolved_ids or DEFAULT_HARNESSES
    detected: list[dict[str, Any]] = []
    for hid in inspect_ids:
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
        "harnesses_total": len(detected),
        "harnesses_installed": sum(1 for h in detected if h["installed"]),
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

    harness_list = ", ".join(f'"{h}"' for h in DEFAULT_HARNESSES)
    files: dict[Path, str] = {
        root / "skill-sync.toml": (
            "# skill-sync v1.0 configuration\n"
            '# Use ["installed"] to sync only harnesses detected on this machine, or list any subset of the 10 below.\n'
            f"harnesses = [{harness_list}]\n"
            'layers = ["skills", "mcp", "memory"]\n'
            'mode = "copy"\n'
        ),
        root / ".agents" / "skills" / "code-review" / "SKILL.md": (
            "---\n"
            "name: code-review\n"
            "description: Systematic pre-merge code review covering correctness, security, and tests.\n"
            "license: MIT\n"
            "compatibility: Cross-agent (agentskills.io v1)\n"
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
