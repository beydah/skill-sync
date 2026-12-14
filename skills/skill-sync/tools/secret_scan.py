#!/usr/bin/env python3
"""Scan canonical .agents/ skills, mcp.json, and memory for plaintext secrets (read-only, CWE-312 safe)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[3] / "src"
if SRC_DIR.is_dir() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from skill_sync.adapters import lint_skills, load_canonical_mcp, load_canonical_memory
from skill_sync.config import SyncConfig


def scan_source(source_root: Path) -> dict:
    cfg = SyncConfig(source_root=source_root, home=Path.home())
    lint = lint_skills(cfg.skills_dir)
    _, mcp_errs = load_canonical_mcp(cfg.mcp_file, allow_literals=False)
    _, mem_errs = load_canonical_memory(cfg.memory_file, allow_literals=False)
    issues = list(lint["issues"]) + mcp_errs + mem_errs
    return {
        "status": "fail" if issues else "pass",
        "source": str(source_root),
        "skills_checked": lint["checked"],
        "issues": issues,
        "warnings": lint["warnings"],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit canonical .agents/ source for leaked secrets.")
    ap.add_argument("--source", default=".", help="Canonical source root")
    ap.add_argument("--json", action="store_true", help="Print JSON output")
    ap.add_argument("--selftest", action="store_true", help="Run built-in self-test")
    args = ap.parse_args(argv)

    if args.selftest:
        from skill_sync.security import scan_mcp_config_for_secrets

        synthetic = "sk-proj-" + ("a" * 24)
        assert scan_mcp_config_for_secrets({"a": {"env": {"KEY": "${KEY}"}}}) == []
        hits = scan_mcp_config_for_secrets({"a": {"env": {"KEY": synthetic}}})
        assert hits and all(synthetic not in h for h in hits)
        print(json.dumps({"status": "ok", "selftest": "pass"}))
        return 0

    res = scan_source(Path(args.source).expanduser().resolve())
    print(json.dumps(res, indent=2) if args.json else f"secret_scan: {res['status']} ({len(res['issues'])} issues)")
    return 1 if res["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
