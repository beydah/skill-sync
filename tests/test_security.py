"""Security tests: naming rules, secret detection, and lint checks."""

from __future__ import annotations

from pathlib import Path

from skill_sync.adapters import lint_skills
from skill_sync.security import is_valid_skill_name, scan_mcp_config_for_secrets


def test_skill_name_validation() -> None:
    assert is_valid_skill_name("code-review")
    assert is_valid_skill_name("ops_triage_2")
    assert not is_valid_skill_name("../escape")
    assert not is_valid_skill_name("UpperCase")
    assert not is_valid_skill_name("has space")
    assert not is_valid_skill_name("")


def test_secret_scanner_allows_env_refs_and_blocks_literals() -> None:
    safe = {"github": {"env": {"GITHUB_TOKEN": "${GITHUB_TOKEN}", "OPTIONAL": "${OPT:-default}"}}}
    assert scan_mcp_config_for_secrets(safe) == []

    leaked = {"openai": {"env": {"OPENAI_API_KEY": "sk-proj-1234567890abcdefghijklmnop"}}}
    hits = scan_mcp_config_for_secrets(leaked)
    assert hits


def test_lint_flags_plaintext_secret_in_skill_file(source_repo: Path) -> None:
    leak_file = source_repo / ".agents/skills/code-review/references/leak.md"
    leak_file.write_text("token: sk-ant-api03-1234567890abcdefghijklmno\n", encoding="utf-8")
    res = lint_skills(source_repo / ".agents/skills")
    assert res["status"] == "fail"
    assert any("plaintext secret" in i for i in res["issues"])
