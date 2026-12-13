"""Tests for skills/skill-sync/tools/drift_diff.py."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "drift_diff.py"


def test_drift_diff_emits_unified_diff(tmp_path: Path) -> None:
    src = tmp_path / "src"
    home = tmp_path / "home"
    (src / ".agents" / "memory").mkdir(parents=True)
    home.mkdir()
    (src / ".agents" / "memory" / "MEMORY.md").write_text("# Memory\n\n- Keep diffs clean.\n", encoding="utf-8")

    p = subprocess.run(
        [sys.executable, str(TOOL), "--source", str(src), "--home", str(home), "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(p.stdout)
    assert data["status"] == "changes"
    assert data["count"] == 5
    assert any("Keep diffs clean." in d["diff"] for d in data["diffs"])
