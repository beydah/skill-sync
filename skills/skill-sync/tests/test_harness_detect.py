"""Tests for skills/skill-sync/tools/harness_detect.py (10 supported harnesses)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "harness_detect.py"


def test_harness_detect_selftest_and_fake_home(tmp_path: Path) -> None:
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".openbot").mkdir()
    (tmp_path / ".config" / "opencode").mkdir(parents=True)
    (tmp_path / ".codeium" / "windsurf").mkdir(parents=True)

    p = subprocess.run(
        [sys.executable, str(TOOL), "--home", str(tmp_path), "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(p.stdout)
    assert data["status"] == "ok"
    assert data["total_supported"] == 10
    assert data["installed_count"] == 4
    assert len(data["harnesses"]) == 10
    ids = {h["id"] for h in data["harnesses"]}
    assert ids == {"claude", "codex", "cursor", "antigravity", "openbot", "copilot", "windsurf", "opencode", "gemini", "cline"}
