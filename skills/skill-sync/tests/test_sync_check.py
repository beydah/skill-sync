"""Tests for skills/skill-sync/tools/sync_check.py."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "sync_check.py"


def test_sync_check_reports_drift_without_writing(tmp_path: Path) -> None:
    src = tmp_path / "src"
    home = tmp_path / "home"
    (src / ".agents" / "skills" / "demo").mkdir(parents=True)
    home.mkdir()
    (src / ".agents" / "skills" / "demo" / "SKILL.md").write_text(
        "---\nname: demo\ndescription: Demo skill for dry-run parity check.\n---\n\nRun checks.\n",
        encoding="utf-8",
    )
    p = subprocess.run(
        [sys.executable, str(TOOL), "--source", str(src), "--home", str(home), "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(p.stdout)
    assert data["status"] == "drifted"
    assert data["pending"] > 0
    assert not (home / ".claude" / "skills" / "demo" / "SKILL.md").exists()
