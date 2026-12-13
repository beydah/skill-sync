#!/usr/bin/env python3
"""Read-only dry-run parity checker across all selected AI harnesses."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[3] / "src"
if SRC_DIR.is_dir() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_sync.config import DEFAULT_HARNESSES, DEFAULT_LAYERS, SyncConfig
from skill_sync.engine import build_plan


def check_sync(source_root: Path, home: Path, harnesses: tuple[str, ...] = DEFAULT_HARNESSES) -> dict:
    cfg = SyncConfig(source_root=source_root, home=home, harnesses=harnesses, layers=DEFAULT_LAYERS, apply=False)
    plan = build_plan(cfg)
    status = "fail" if plan.errors else ("drifted" if plan.actions else "pass")
    return {
        "status": status,
        "in_sync": plan.in_sync,
        "pending": len(plan.actions),
        "changes": [a.to_dict() for a in plan.actions],
        "errors": plan.errors,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Dry-run parity check across AI harnesses.")
    ap.add_argument("--source", default=".", help="Canonical source root")
    ap.add_argument("--home", default=None, help="Override $HOME directory")
    ap.add_argument("--harnesses", default=None, help="Comma-separated harness IDs")
    ap.add_argument("--json", action="store_true", help="Print JSON output")
    ap.add_argument("--selftest", action="store_true", help="Run built-in self-test")
    args = ap.parse_args(argv)

    if args.selftest:
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            res = check_sync(Path(td), Path(td))
            assert res["status"] == "pass"
        print(json.dumps({"status": "ok", "selftest": "pass"}))
        return 0

    harnesses = tuple(h.strip() for h in args.harnesses.split(",") if h.strip()) if args.harnesses else DEFAULT_HARNESSES
    res = check_sync(
        Path(args.source).expanduser().resolve(),
        Path(args.home).expanduser().resolve() if args.home else Path.home(),
        harnesses=harnesses,
    )
    print(json.dumps(res, indent=2) if args.json else f"sync_check: {res['status']} ({res['pending']} pending)")
    return 1 if res["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
