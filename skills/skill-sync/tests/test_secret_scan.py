"""Tests for skills/skill-sync/tools/secret_scan.py."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "secret_scan.py"


def test_secret_scan_detects_leak_and_passes_clean_source(tmp_path: Path) -> None:
    agents = tmp_path / ".agents"
    agents.mkdir()
    (agents / "mcp.json").write_text(
        json.dumps({"mcpServers": {"gh": {"env": {"TOKEN": "${GH_TOKEN}"}}}}),
        encoding="utf-8",
    )
    ok = subprocess.run([sys.executable, str(TOOL), "--source", str(tmp_path), "--json"], capture_output=True, text=True)
    assert ok.returncode == 0
    assert json.loads(ok.stdout)["status"] == "pass"

    (agents / "mcp.json").write_text(
        json.dumps({"mcpServers": {"gh": {"env": {"TOKEN": "ghp_" + "A" * 28}}}}),
        encoding="utf-8",
    )
    bad = subprocess.run([sys.executable, str(TOOL), "--source", str(tmp_path), "--json"], capture_output=True, text=True)
    assert bad.returncode == 1
    assert json.loads(bad.stdout)["status"] == "fail"
