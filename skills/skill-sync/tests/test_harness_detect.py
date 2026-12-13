"""Tests for skills/skill-sync/tools/harness_detect.py."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "harness_detect.py"


def test_harness_detect_selftest_and_fake_home(tmp_path: Path) -> None:
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".openbot").mkdir()
    p = subprocess.run(
        [sys.executable, str(TOOL), "--home", str(tmp_path), "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(p.stdout)
    assert data["status"] == "ok"
    assert data["installed_count"] == 2
    assert len(data["harnesses"]) == 5
