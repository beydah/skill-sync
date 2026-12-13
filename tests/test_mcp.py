"""Tests for MCP server syncing across JSON, Codex TOML, and OpenBot schemas + secret guard."""

from __future__ import annotations

import json
from pathlib import Path

from skill_sync.config import SyncConfig
from skill_sync.engine import apply_plan, build_plan


def test_mcp_sync_preserves_existing_keys_and_formats_all_harnesses(source_repo: Path, fake_home: Path) -> None:
    # Seed existing user settings in Claude JSON and Codex TOML
    (fake_home / ".claude.json").write_text(
        json.dumps({"theme": "dark", "mcpServers": {"custom": {"command": "echo"}}}),
        encoding="utf-8",
    )
    (fake_home / ".codex").mkdir(parents=True)
    (fake_home / ".codex/config.toml").write_text('model = "gpt-5"\n', encoding="utf-8")

    cfg = SyncConfig(source_root=source_repo, home=fake_home, layers=("mcp",), apply=True)
    plan = build_plan(cfg)
    assert not plan.errors
    assert plan.mcp_servers_found == 2
    res = apply_plan(plan)
    assert res["status"] == "applied"

    # Claude JSON preserved theme & custom server + added canonical servers
    claude_doc = json.loads((fake_home / ".claude.json").read_text(encoding="utf-8"))
    assert claude_doc["theme"] == "dark"
    assert "custom" in claude_doc["mcpServers"]
    assert "github" in claude_doc["mcpServers"]
    assert claude_doc["mcpServers"]["github"]["env"]["GITHUB_TOKEN"] == "${GITHUB_TOKEN}"

    # Codex TOML preserved model and appended managed [mcp_servers.*] tables
    codex_toml = (fake_home / ".codex/config.toml").read_text(encoding="utf-8")
    assert 'model = "gpt-5"' in codex_toml
    assert "[mcp_servers.github]" in codex_toml
    assert "[mcp_servers.docs]" in codex_toml
    assert 'url = "https://docs.example.com/mcp"' in codex_toml

    # Cursor & Antigravity JSON created
    assert "github" in json.loads((fake_home / ".cursor/mcp.json").read_text(encoding="utf-8"))["mcpServers"]
    assert "github" in json.loads((fake_home / ".gemini/config/mcp_config.json").read_text(encoding="utf-8"))["mcpServers"]

    # OpenBot mcp-servers.json created with http + stdio transports
    ob_mcp = json.loads((fake_home / ".openbot/mcp-servers.json").read_text(encoding="utf-8"))
    by_id = {s["id"]: s for s in ob_mcp["servers"]}
    assert by_id["docs"]["transport"] == "http"
    assert by_id["github"]["transport"] == "stdio"

    # Idempotent re-run
    assert not build_plan(cfg).actions


def test_secret_guard_blocks_plaintext_api_keys(source_repo: Path, fake_home: Path) -> None:
    bad_key = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"
    (source_repo / ".agents/mcp.json").write_text(
        json.dumps({"mcpServers": {"github": {"command": "npx", "env": {"GITHUB_TOKEN": bad_key}}}}),
        encoding="utf-8",
    )

    cfg = SyncConfig(source_root=source_repo, home=fake_home, layers=("mcp",))
    plan = build_plan(cfg)
    assert plan.errors
    assert any("secret guard" in e for e in plan.errors)

    # Escape hatch works only when explicitly enabled
    override_cfg = SyncConfig(source_root=source_repo, home=fake_home, layers=("mcp",), allow_literals=True)
    assert not build_plan(override_cfg).errors
