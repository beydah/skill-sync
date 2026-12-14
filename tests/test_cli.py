"""End-to-end CLI tests: 10 harnesses, installed filter, pull, --strict CI exit, and lockfile."""

from __future__ import annotations

import json
from pathlib import Path

from skill_sync.cli import main


def test_cli_init_sync_lock_status_strict_diff_doctor_lint_list(tmp_path: Path, fake_home: Path, capsys) -> None:
    ws = tmp_path / "my-agents"

    # 1. init
    assert main(["init", "--source", str(ws), "--json"]) == 0
    init_out = json.loads(capsys.readouterr().out)
    assert init_out["status"] == "ok"
    assert len(init_out["created"]) == 4

    # 2. lint (agentskills.io pass)
    assert main(["lint", "--source", str(ws), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "pass"

    # 3. list
    assert main(["list", "--source", str(ws), "--home", str(fake_home), "--json"]) == 0
    list_out = json.loads(capsys.readouterr().out)
    assert list_out["skills"][0]["slug"] == "code-review"
    assert list_out["mcp_servers"] == ["github"]

    # 4. status --strict returns exit code 2 when drifted
    assert main(["status", "--source", str(ws), "--home", str(fake_home), "--strict", "--json"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "drifted"

    # 5. dry-run sync (default writes nothing)
    assert main(["sync", "--source", str(ws), "--home", str(fake_home), "--json"]) == 0
    dry_out = json.loads(capsys.readouterr().out)
    assert dry_out["status"] == "dry-run"
    assert len(dry_out["harnesses"]) == 10
    assert dry_out["pending"] > 0
    assert not (fake_home / ".claude/skills/code-review/SKILL.md").exists()

    # 6. diff
    assert main(["diff", "--source", str(ws), "--home", str(fake_home), "--json"]) == 0
    diff_out = json.loads(capsys.readouterr().out)
    assert diff_out["status"] == "changes"

    # 7. apply + --lock writes lockfile & syncs all 10 harnesses
    assert main(["sync", "--source", str(ws), "--home", str(fake_home), "--apply", "--lock", "--json"]) == 0
    app_out = json.loads(capsys.readouterr().out)
    assert app_out["status"] == "applied"
    assert app_out["lockfile"] is not None
    lock_doc = json.loads((ws / "skill-sync.lock.json").read_text(encoding="utf-8"))
    assert lock_doc["schemaVersion"] == 1
    assert len(lock_doc["harnesses"]) == 10
    assert "mcp.json" in lock_doc["canonical"]

    # Spot-check both original & new harnesses
    assert (fake_home / ".claude/skills/code-review/SKILL.md").is_file()
    assert (fake_home / ".openbot/skills.yaml").is_file()
    assert (fake_home / ".copilot/mcp-config.json").is_file()
    assert (fake_home / ".config/opencode/opencode.json").is_file()
    assert (fake_home / ".cline/cline_mcp_settings.json").is_file()

    # 8. status --strict & doctor should now return 0 (pass)
    assert main(["status", "--source", str(ws), "--home", str(fake_home), "--strict", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "pass"

    assert main(["doctor", "--source", str(ws), "--home", str(fake_home), "--json"]) == 0
    doc_out = json.loads(capsys.readouterr().out)
    assert doc_out["status"] == "pass"
    assert doc_out["harnesses_total"] == 10
    assert doc_out["drifted"] == 0


def test_cli_harnesses_installed_selector_and_aliases(source_repo: Path, fake_home: Path, capsys) -> None:
    # Only create detect dirs for claude + opencode
    (fake_home / ".claude").mkdir()
    (fake_home / ".config/opencode").mkdir(parents=True)

    assert main(["sync", "--source", str(source_repo), "--home", str(fake_home), "--harnesses", "installed", "--apply", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "applied"
    assert out["harnesses"] == ["claude", "opencode"]
    assert (fake_home / ".claude/skills/code-review/SKILL.md").is_file()
    assert (fake_home / ".config/opencode/opencode.json").is_file()
    assert not (fake_home / ".cline").exists()

    # Friendly alias support (github-copilot -> copilot, gemini-cli -> gemini)
    assert main(["sync", "--source", str(source_repo), "--home", str(fake_home), "--harnesses", "github-copilot,gemini-cli", "--json"]) == 0
    alias_out = json.loads(capsys.readouterr().out)
    assert alias_out["harnesses"] == ["copilot", "gemini"]


def test_cli_pull_roundtrip_from_opencode(source_repo: Path, fake_home: Path, tmp_path: Path, capsys) -> None:
    # Seed opencode from source_repo first
    assert main(["sync", "--source", str(source_repo), "--home", str(fake_home), "--harnesses", "opencode", "--apply", "--json"]) == 0
    capsys.readouterr()

    # Reverse-import from opencode into a brand-new empty canonical workspace
    pulled_ws = tmp_path / "pulled-agents"
    pulled_ws.mkdir()

    # Dry-run first
    assert main(["pull", "--from", "opencode", "--source", str(pulled_ws), "--home", str(fake_home), "--json"]) == 0
    dry = json.loads(capsys.readouterr().out)
    assert dry["status"] == "dry-run"
    assert dry["pending"] >= 3
    assert not (pulled_ws / ".agents/mcp.json").exists()

    # Apply pull
    assert main(["pull", "--from", "opencode", "--source", str(pulled_ws), "--home", str(fake_home), "--apply", "--json"]) == 0
    done = json.loads(capsys.readouterr().out)
    assert done["status"] == "applied"
    assert (pulled_ws / ".agents/skills/code-review/SKILL.md").is_file()
    pulled_mcp = json.loads((pulled_ws / ".agents/mcp.json").read_text(encoding="utf-8"))
    assert pulled_mcp["mcpServers"]["github"]["command"] == "npx"
    assert pulled_mcp["mcpServers"]["github"]["args"] == ["-y", "@modelcontextprotocol/server-github"]
    assert pulled_mcp["mcpServers"]["docs"]["url"] == "https://docs.example.com/mcp"
    assert "Always run tests before commit." in (pulled_ws / ".agents/memory/MEMORY.md").read_text(encoding="utf-8")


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
    assert (proj / ".vscode/mcp.json").is_file()
    assert (proj / ".windsurf/rules/skill-code-review.md").is_file()
    assert (proj / "opencode.json").is_file()
    assert (proj / ".openbot/skills.yaml").is_file()
