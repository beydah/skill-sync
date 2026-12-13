#!/usr/bin/env python3
"""Collect unified diffs for every drifted skill, MCP, or memory target (read-only)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[3] / "src"
if SRC_DIR.is_dir() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_sync.config import SyncConfig
from skill_sync.engine import build_plan


def collect_diffs(source_root: Path, home: Path) -> dict:
    plan = build_plan(SyncConfig(source_root=source_root, home=home, apply=False))
    return {
        "status": "fail" if plan.errors else ("changes" if plan.actions else "pass"),
        "count": len(plan.actions),
        "diffs": [{**a.to_dict(), "diff": a.diff} for a in plan.actions],
        "errors": plan.errors,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Inspect unified diffs across all drifted targets.")
    ap.add_argument("--source", default=".", help="Canonical source root")
    ap.add_argument("--home", default=None, help="Override $HOME directory")
    ap.add_argument("--json", action="store_true", help="Print JSON output")
    ap.add_argument("--selftest", action="store_true", help="Run built-in self-test")
    args = ap.parse_args(argv)

    if args.selftest:
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            res = collect_diffs(Path(td), Path(td))
            assert res["status"] == "pass" and res["count"] == 0
        print(json.dumps({"status": "ok", "selftest": "pass"}))
        return 0

    res = collect_diffs(
        Path(args.source).expanduser().resolve(),
        Path(args.home).expanduser().resolve() if args.home else Path.home(),
    )
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        for item in res["diffs"]:
            print(f"=== [{item['harness']}:{item['layer']}] {item['dst']} ===\n{item['diff']}")
    return 1 if res["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
