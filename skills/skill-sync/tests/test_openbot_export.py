"""Tests for skills/skill-sync/tools/openbot_export.py."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "openbot_export.py"


def test_openbot_export_compiles_skills_yaml(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    out_yaml = tmp_path / "skills.yaml"
    p = subprocess.run(
        [sys.executable, str(TOOL), "--source", str(repo_root), "--out", str(out_yaml), "--write", "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(p.stdout)
    assert data["status"] == "ok"
    assert data["skills_count"] >= 1
    assert out_yaml.is_file()
    assert "slug: skill-sync" in out_yaml.read_text(encoding="utf-8")
