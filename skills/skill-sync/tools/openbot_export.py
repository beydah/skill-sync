#!/usr/bin/env python3
"""Compile canonical .agents/skills/*/SKILL.md into OpenBot (openbot.run) skills.yaml."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[3] / "src"
if SRC_DIR.is_dir() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_sync.adapters import discover_skills, render_openbot_skills_yaml
from skill_sync.config import SyncConfig


def export_openbot_yaml(source_root: Path) -> dict:
    cfg = SyncConfig(source_root=source_root, home=Path.home())
    specs, errs = discover_skills(cfg.skills_dir)
    if errs:
        return {"status": "fail", "skills_count": 0, "yaml": "", "errors": errs}
    return {
        "status": "ok",
        "skills_count": len(specs),
        "yaml": render_openbot_skills_yaml(specs),
        "errors": [],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Preview or export OpenBot skills.yaml from canonical skills.")
    ap.add_argument("--source", default=".", help="Canonical source root")
    ap.add_argument("--out", default=None, help="Optional output file path (requires --write)")
    ap.add_argument("--write", action="store_true", help="Write compiled YAML to --out")
    ap.add_argument("--json", action="store_true", help="Print JSON output")
    ap.add_argument("--selftest", action="store_true", help="Run built-in self-test")
    args = ap.parse_args(argv)

    if args.selftest:
        res = export_openbot_yaml(Path(__file__).resolve().parents[3])
        assert res["status"] == "ok" and "slug: skill-sync" in res["yaml"]
        print(json.dumps({"status": "ok", "selftest": "pass"}))
        return 0

    res = export_openbot_yaml(Path(args.source).expanduser().resolve())
    if args.write and args.out and res["status"] == "ok":
        out_path = Path(args.out).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(res["yaml"], encoding="utf-8", newline="\n")
        res["written"] = str(out_path)
    print(json.dumps(res, indent=2) if args.json else res["yaml"])
    return 1 if res["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
