"""End-to-end CLI tests covering every subcommand and --json contract."""

from __future__ import annotations

import json
from pathlib import Path

from skill_sync.cli import main


def test_cli_init_sync_status_diff_doctor_lint_list(tmp_path: Path, fake_home: Path, capsys) -> None:
    ws = tmp_path / "my-agents"

    # 1. init
    assert main(["init", "--source", str(ws), "--json"]) == 0
    init_out = json.loads(capsys.readouterr().out)
    assert init_out["status"] == "ok"
    assert len(init_out["created"]) == 4

    # 2. lint
    assert main(["lint", "--source", str(ws), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "pass"

    # 3. list
    assert main(["list", "--source", str(ws), "--home", str(fake_home), "--json"]) == 0
    list_out = json.loads(capsys.readouterr().out)
    assert list_out["skills"][0]["slug"] == "code-review"
    assert list_out["mcp_servers"] == ["github"]

    # 4. dry-run sync (default writes nothing)
    assert main(["sync", "--source", str(ws), "--home", str(fake_home), "--json"]) == 0
    dry_out = json.loads(capsys.readouterr().out)
    assert dry_out["status"] == "dry-run"
    assert dry_out["pending"] > 0
    assert not (fake_home / ".claude/skills/code-review/SKILL.md").exists()

    # 5. diff
    assert main(["diff", "--source", str(ws), "--home", str(fake_home), "--json"]) == 0
    diff_out = json.loads(capsys.readouterr().out)
    assert diff_out["status"] == "changes"

    # 6. apply
    assert main(["sync", "--source", str(ws), "--home", str(fake_home), "--apply", "--json"]) == 0
    app_out = json.loads(capsys.readouterr().out)
    assert app_out["status"] == "applied"
    assert (fake_home / ".claude/skills/code-review/SKILL.md").is_file()
    assert (fake_home / ".openbot/skills.yaml").is_file()

    # 7. status & doctor should now be 100% clean pass
    assert main(["status", "--source", str(ws), "--home", str(fake_home), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "pass"

    assert main(["doctor", "--source", str(ws), "--home", str(fake_home), "--json"]) == 0
    doc_out = json.loads(capsys.readouterr().out)
    assert doc_out["status"] == "pass"
    assert doc_out["drifted"] == 0


def test_cli_project_scope_and_symlink_mode(source_repo: Path, fake_home: Path, tmp_path: Path, capsys) -> None:
    proj = tmp_path / "my-project"
    proj.mkdir()
    rc = main(
        [
            "sync",
            "--source",
            str(source_repo),
            "--home",
            str(fake_home),
            "--project",
            str(proj),
            "--mode",
            "symlink",
            "--apply",
            "--json",
        ]
    )
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "applied"
    assert (proj / ".claude/skills/code-review/SKILL.md").exists()
    assert (proj / ".mcp.json").is_file()
    assert (proj / ".openbot/skills.yaml").is_file()
