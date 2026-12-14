"""Command-line interface for skill-sync (10 AI harnesses, pull, strict CI status, lockfile)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Sequence

from skill_sync import __version__
from skill_sync.adapters import discover_skills, lint_skills, load_canonical_mcp, load_canonical_memory
from skill_sync.config import DEFAULT_HARNESSES, DEFAULT_LAYERS, SyncConfig, load_manifest
from skill_sync.engine import apply_plan, build_plan, init_workspace, pull_from_harness, run_doctor


class _Style:
    def __init__(self) -> None:
        self.enabled = sys.stdout.isatty() and not os.environ.get("NO_COLOR")

    def wrap(self, code: str, text: str) -> str:
        return f"\033[{code}m{text}\033[0m" if self.enabled else text

    def bold(self, s: str) -> str:
        return self.wrap("1", s)

    def green(self, s: str) -> str:
        return self.wrap("32", s)

    def yellow(self, s: str) -> str:
        return self.wrap("33", s)

    def red(self, s: str) -> str:
        return self.wrap("31", s)

    def cyan(self, s: str) -> str:
        return self.wrap("36", s)

    def dim(self, s: str) -> str:
        return self.wrap("2", s)


def _csv(raw: str | None, default: tuple[str, ...]) -> tuple[str, ...]:
    if not raw:
        return default
    parts = [p.strip().lower() for p in raw.split(",") if p.strip()]
    return tuple(parts) if parts else default


def _build_config(args: argparse.Namespace) -> SyncConfig:
    source_root = Path(getattr(args, "source", ".")).expanduser().resolve()
    home = Path(getattr(args, "home", None) or Path.home()).expanduser().resolve()
    manifest = load_manifest(source_root)

    manifest_harnesses = manifest.get("harnesses", DEFAULT_HARNESSES)
    if isinstance(manifest_harnesses, str):
        default_harnesses = (manifest_harnesses,)
    else:
        default_harnesses = tuple(manifest_harnesses)

    default_layers = tuple(manifest.get("layers", DEFAULT_LAYERS))
    default_mode = str(manifest.get("mode", "copy"))

    project_arg = getattr(args, "project", None)
    openbot_arg = getattr(args, "openbot_dir", None)

    return SyncConfig(
        source_root=source_root,
        home=home,
        project_dir=Path(project_arg).expanduser().resolve() if project_arg else None,
        openbot_dir=Path(openbot_arg).expanduser().resolve() if openbot_arg else None,
        harnesses=_csv(getattr(args, "harnesses", None), default_harnesses),
        layers=_csv(getattr(args, "layers", None), default_layers),
        mode=getattr(args, "mode", None) or default_mode,
        apply=bool(getattr(args, "apply", False)),
        prune=bool(getattr(args, "prune", False)),
        lock=bool(getattr(args, "lock", False)),
        strict=bool(getattr(args, "strict", False)),
        allow_literals=bool(getattr(args, "allow_literals", False)),
        only_skills=_csv(getattr(args, "skills", None), ()),
    )


def _add_common_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument("--source", default=".", help="Canonical source repo root (default: .)")
    p.add_argument("--home", default=None, help="Override user home directory (useful for testing)")
    p.add_argument("--project", default=None, help="Sync into a project workspace instead of global $HOME")
    p.add_argument("--openbot-dir", default=None, help="Override OpenBot (openbot.run) tenant/config directory")
    p.add_argument(
        "--harnesses",
        default=None,
        help=(
            "Comma-separated harnesses, 'all' (10 harnesses), or 'installed': "
            + ",".join(DEFAULT_HARNESSES)
        ),
    )
    p.add_argument(
        "--layers",
        default=None,
        help="Comma-separated layers: skills,mcp,memory",
    )
    p.add_argument("--skills", default=None, help="Comma-separated subset of skill slugs to sync")
    p.add_argument("--allow-literals", action="store_true", help="Allow literal values in MCP/memory (disables secret guard)")
    p.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skill-sync",
        description=(
            "Sync AI agent skills, MCP tools, and shared memory across 10 harnesses "
            "(Claude Code, Codex, Cursor, Antigravity, OpenBot, GitHub Copilot, Windsurf, "
            "OpenCode, Gemini CLI, Cline) from one canonical .agents/ source."
        ),
    )
    parser.add_argument("--version", action="version", version=f"skill-sync {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Bootstrap a canonical .agents/ workspace + skill-sync.toml")
    p_init.add_argument("--source", default=".", help="Directory to initialize (default: .)")
    p_init.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")

    p_sync = sub.add_parser("sync", help="Plan or apply sync across harnesses (dry-run by default)")
    _add_common_flags(p_sync)
    p_sync.add_argument("--apply", action="store_true", help="Write changes to disk (default is dry-run)")
    p_sync.add_argument("--mode", choices=("copy", "symlink"), default=None, help="File sync strategy (default: copy)")
    p_sync.add_argument("--prune", action="store_true", help="Remove stale files inside synced skills (preserves LOCAL.md)")
    p_sync.add_argument("--lock", action="store_true", help="Write SHA-256 skill-sync.lock.json after applying")

    p_pull = sub.add_parser("pull", help="Reverse-import skills, MCP, and memory from an existing harness into .agents/")
    _add_common_flags(p_pull)
    p_pull.add_argument("--from", dest="from_harness", required=True, help="Source harness ID to import from (e.g. claude, cursor, windsurf)")
    p_pull.add_argument("--apply", action="store_true", help="Write imported files into canonical .agents/ (default is dry-run)")

    p_status = sub.add_parser("status", help="Show drift summary across harnesses and layers")
    _add_common_flags(p_status)
    p_status.add_argument(
        "--strict",
        "--ci",
        dest="strict",
        action="store_true",
        help="Exit with code 2 when drift is detected (for CI pipelines)",
    )

    p_diff = sub.add_parser("diff", help="Print unified diffs for all pending changes")
    _add_common_flags(p_diff)

    p_doctor = sub.add_parser("doctor", help="Check installed harnesses (10), agentskills.io lint, secrets, and drift")
    _add_common_flags(p_doctor)

    p_lint = sub.add_parser("lint", help="Validate SKILL.md against agentskills.io spec and secret hygiene")
    p_lint.add_argument("--source", default=".", help="Canonical source repo root (default: .)")
    p_lint.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")

    p_list = sub.add_parser("list", help="List canonical skills, MCP servers, and memory source")
    _add_common_flags(p_list)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    st = _Style()

    if args.command == "init":
        res = init_workspace(Path(args.source).expanduser().resolve())
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(st.bold("skill-sync init"))
            for p in res["created"]:
                print(f"  {st.green('+')} {p}")
            for p in res["skipped"]:
                print(f"  {st.dim('=')} {p} (exists)")
            print(st.dim("\nNext: run `skill-sync sync` (or `--harnesses installed`) to preview, then `--apply`."))
        return 0

    if args.command == "lint":
        cfg = SyncConfig(source_root=Path(args.source).expanduser().resolve(), home=Path.home())
        res = lint_skills(cfg.skills_dir)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            badge = st.green("PASS") if res["status"] == "pass" else (st.yellow("WARN") if res["status"] == "warn" else st.red("FAIL"))
            print(f"{st.bold('skill-sync lint')} [{badge}] — checked {res['checked']} skill(s)")
            for err in res["issues"]:
                print(f"  {st.red('x')} {err}")
            for warn in res["warnings"]:
                print(f"  {st.yellow('!')} {warn}")
        return 1 if res["status"] == "fail" else 0

    cfg = _build_config(args)

    if args.command == "pull":
        res = pull_from_harness(cfg, args.from_harness, apply=cfg.apply)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            if res["status"] == "fail":
                for err in res["errors"]:
                    print(f"{st.red('ERROR:')} {err}", file=sys.stderr)
                return 1
            if res["dry_run"]:
                if not res["changes"]:
                    print(st.green(f"Canonical .agents/ is already in sync with {res['source_harness']}."))
                else:
                    print(st.bold(f"skill-sync pull --from {res['source_harness']} (dry-run) — {res['pending']} change(s):"))
                    for ch in res["changes"]:
                        sym = st.green("+") if ch["kind"] == "create" else st.yellow("~")
                        print(f"  {sym} [{ch['layer']}] {ch['dst']}")
                    print(st.dim("\nPass --apply to import these files into canonical .agents/."))
            else:
                print(st.green(f"Pulled {res['applied']} file(s) from {res['source_harness']} into {cfg.source_root}."))
        return 1 if res["status"] == "fail" else 0

    if args.command == "list":
        specs, s_errs = discover_skills(cfg.skills_dir, only=cfg.only_skills)
        servers, m_errs = load_canonical_mcp(cfg.mcp_file, allow_literals=cfg.allow_literals)
        mem, mem_errs = load_canonical_memory(cfg.memory_file, allow_literals=cfg.allow_literals)
        payload = {
            "status": "fail" if (s_errs or m_errs or mem_errs) else "ok",
            "skills": [{"slug": s.slug, "name": s.name, "description": s.description, "files": len(s.files)} for s in specs],
            "mcp_servers": sorted(servers.keys()),
            "memory_file": str(cfg.memory_file) if mem is not None else None,
            "errors": s_errs + m_errs + mem_errs,
        }
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(st.bold(f"Canonical source: {cfg.source_root}"))
            print(f"  Skills ({len(specs)}): " + (", ".join(s.slug for s in specs) or "none"))
            print(f"  MCP servers ({len(servers)}): " + (", ".join(sorted(servers)) or "none"))
            print(f"  Memory: {cfg.memory_file if mem is not None else 'none'}")
            for err in payload["errors"]:
                print(f"  {st.red('x')} {err}")
        return 1 if payload["errors"] else 0

    if args.command == "doctor":
        report = run_doctor(cfg)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            badge = st.green("PASS") if report["status"] == "pass" else (st.yellow("WARN") if report["status"] == "warn" else st.red("FAIL"))
            print(f"{st.bold('skill-sync doctor')} [{badge}]")
            print(f"  Source:    {report['source_root']}")
            print(
                f"  Assets:    {report['skills_found']} skill(s), "
                f"{report['mcp_servers_found']} MCP server(s), memory={'yes' if report['memory_found'] else 'no'}"
            )
            print(f"  Harnesses: {report['harnesses_installed']}/{report['harnesses_total']} detected")
            print(f"  Parity:    {report['in_sync']} in sync, {report['drifted']} drifted")
            print("\n  Target Matrix:")
            for h in report["harnesses"]:
                mark = st.green("installed   ") if h["installed"] else st.dim("not detected")
                print(f"    - {h['name']:<22} [{mark}] -> {h['skills_dir']}")
            for err in report["errors"] + report["lint"]["issues"]:
                print(f"  {st.red('x')} {err}")
            for warn in report["warnings"] + report["lint"]["warnings"]:
                print(f"  {st.yellow('!')} {warn}")
        return 1 if report["status"] == "fail" else 0

    plan = build_plan(cfg)

    if args.command == "diff":
        if args.json:
            print(
                json.dumps(
                    {
                        "status": "fail" if plan.errors else ("changes" if plan.actions else "pass"),
                        "diffs": [{**a.to_dict(), "diff": a.diff} for a in plan.actions],
                        "errors": plan.errors,
                    },
                    indent=2,
                )
            )
            return 1 if plan.errors else 0
        if plan.errors:
            for err in plan.errors:
                print(f"{st.red('ERROR:')} {err}", file=sys.stderr)
            return 1
        if not plan.actions:
            print(st.green("Everything is in sync. Zero drift."))
            return 0
        for act in plan.actions:
            print(st.bold(f"=== [{act.harness}:{act.layer}] {act.kind.upper()} {act.dst} ==="))
            print(act.diff or f"({act.kind})\n")
        return 0

    if args.command == "status":
        status = "fail" if plan.errors else ("drifted" if plan.actions else "pass")
        payload = {
            "status": status,
            "harnesses": plan.harnesses,
            "layers": plan.layers,
            "in_sync": plan.in_sync,
            "pending": len(plan.actions),
            "changes": [a.to_dict() for a in plan.actions],
            "errors": plan.errors,
            "warnings": plan.warnings,
        }
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            badge = st.green("IN SYNC") if status == "pass" else (st.yellow(f"DRIFT ({len(plan.actions)})") if status == "drifted" else st.red("FAIL"))
            print(f"{st.bold('skill-sync status')} [{badge}] — {plan.in_sync} up-to-date, {len(plan.actions)} pending")
            for act in plan.actions:
                print(f"  {st.cyan(act.harness):<18} {act.layer:<7} {act.kind:<7} {act.dst}")
            for err in plan.errors:
                print(f"  {st.red('x')} {err}")
        if status == "fail":
            return 1
        if status == "drifted" and cfg.strict:
            return 2
        return 0

    # sync command
    if plan.errors:
        payload = {"status": "fail", "applied": 0, "changes": [], "errors": plan.errors}
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            for err in plan.errors:
                print(f"{st.red('ERROR:')} {err}", file=sys.stderr)
        return 1

    if not cfg.apply:
        status = "pass" if not plan.actions else "dry-run"
        payload = {
            "status": status,
            "dry_run": True,
            "mode": cfg.mode,
            "harnesses": plan.harnesses,
            "in_sync": plan.in_sync,
            "pending": len(plan.actions),
            "changes": [a.to_dict() for a in plan.actions],
            "warnings": plan.warnings,
        }
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            if not plan.actions:
                print(st.green(f"All {plan.in_sync} target items are already in sync."))
            else:
                print(st.bold(f"skill-sync dry-run ({cfg.mode}, {len(plan.harnesses)} harnesses) — {len(plan.actions)} pending change(s):"))
                for act in plan.actions:
                    sym = {"create": st.green("+"), "update": st.yellow("~"), "symlink": st.cyan("@"), "prune": st.red("-")}[act.kind]
                    print(f"  {sym} [{act.harness}:{act.layer}] {act.dst}")
                print(st.dim("\nPass --apply to write these changes."))
        return 0

    applied = apply_plan(plan, cfg=cfg)
    payload = {
        **applied,
        "mode": cfg.mode,
        "harnesses": plan.harnesses,
        "in_sync_before": plan.in_sync,
        "changes": [a.to_dict() for a in plan.actions],
    }
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        if applied["status"] == "fail":
            for err in applied["errors"]:
                print(f"{st.red('ERROR:')} {err}", file=sys.stderr)
            return 1
        print(
            st.green(
                f"Synced cleanly across {len(plan.harnesses)} harness(es): {applied['applied']} written, "
                f"{applied['pruned']} pruned, {plan.in_sync} already up-to-date."
            )
        )
        if applied["lockfile"]:
            print(st.dim(f"Lockfile updated: {applied['lockfile']}"))
        if applied["fallback_copies"]:
            print(st.yellow(f"Note: {applied['fallback_copies']} symlink(s) fell back to copy on this OS."))
    return 1 if applied["status"] == "fail" else 0
