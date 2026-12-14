#!/usr/bin/env python3
"""Detect installed AI harnesses (all 10 supported) and report exact target paths (read-only)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[3] / "src"
if SRC_DIR.is_dir() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_sync.config import DEFAULT_HARNESSES, resolve_harness


def detect_harnesses(home: Path, project_dir: Path | None = None, openbot_dir: Path | None = None) -> dict:
    items = []
    for hid in DEFAULT_HARNESSES:
        hp = resolve_harness(hid, home=home, project_dir=project_dir, openbot_dir=openbot_dir)
        items.append(
            {
                "id": hp.id,
                "name": hp.display_name,
                "installed": hp.detect_dir.exists(),
                "skills_dir": str(hp.skills_dir),
                "mcp_file": str(hp.mcp_file),
                "memory_file": str(hp.memory_file),
                "mcp_format": hp.mcp_format,
                "skills_format": hp.skills_format,
            }
        )
    return {
        "status": "ok",
        "home": str(home),
        "total_supported": len(items),
        "installed_count": sum(1 for x in items if x["installed"]),
        "harnesses": items,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Detect installed AI harnesses (10 supported).")
    ap.add_argument("--home", default=None, help="Override $HOME directory")
    ap.add_argument("--project", default=None, help="Project workspace path")
    ap.add_argument("--openbot-dir", default=None, help="Custom OpenBot directory")
    ap.add_argument("--json", action="store_true", help="Print JSON output")
    ap.add_argument("--selftest", action="store_true", help="Run built-in self-test")
    args = ap.parse_args(argv)

    if args.selftest:
        res = detect_harnesses(Path.home())
        assert res["status"] == "ok" and len(res["harnesses"]) == 10
        print(json.dumps({"status": "ok", "selftest": "pass", "total_supported": res["total_supported"]}))
        return 0

    res = detect_harnesses(
        home=Path(args.home).expanduser().resolve() if args.home else Path.home(),
        project_dir=Path(args.project).expanduser().resolve() if args.project else None,
        openbot_dir=Path(args.openbot_dir).expanduser().resolve() if args.openbot_dir else None,
    )
    print(json.dumps(res, indent=2) if args.json else f"{res['installed_count']}/{res['total_supported']} harnesses detected")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
