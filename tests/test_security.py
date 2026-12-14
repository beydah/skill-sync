"""Security tests: naming rules, CWE-312 zero-leak secret detection, and agentskills.io lint."""

from __future__ import annotations

from pathlib import Path

from skill_sync.adapters import lint_skills
from skill_sync.security import is_valid_skill_name, scan_mcp_config_for_secrets, validate_agentskills_frontmatter


def test_skill_name_validation() -> None:
    assert is_valid_skill_name("code-review")
    assert is_valid_skill_name("ops_triage_2")
    assert not is_valid_skill_name("../escape")
    assert not is_valid_skill_name("UpperCase")
    assert not is_valid_skill_name("has space")
    assert not is_valid_skill_name("")


def test_secret_scanner_blocks_literals_without_echoing_values() -> None:
    safe = {"github": {"env": {"GITHUB_TOKEN": "${GITHUB_TOKEN}", "OPTIONAL": "${OPT:-default}"}}}
    assert scan_mcp_config_for_secrets(safe) == []

    synthetic_openai = "sk-proj-" + ("A" * 28)
    synthetic_stripe = "sk_live_" + ("B" * 24)
    synthetic_literal = "super-secret-prod-password-123"
    leaked = {
        "openai": {"env": {"OPENAI_API_KEY": synthetic_openai}},
        "stripe": {"env": {"STRIPE_KEY": synthetic_stripe}},
        "db": {"env": {"DB_PASSWORD": synthetic_literal}},
    }
    hits = scan_mcp_config_for_secrets(leaked)
    assert len(hits) == 3
    joined = "\n".join(hits)
    assert "openai-api-key" in joined
    assert "stripe-live-key" in joined
    assert synthetic_openai not in joined
    assert synthetic_stripe not in joined
    assert synthetic_literal not in joined


def test_lint_flags_plaintext_secret_in_skill_file(source_repo: Path) -> None:
    synthetic_ant = "sk-ant-api03-" + ("z" * 28)
    leak_file = source_repo / ".agents/skills/code-review/references/leak.md"
    leak_file.write_text(f"token: {synthetic_ant}\n", encoding="utf-8")
    res = lint_skills(source_repo / ".agents/skills")
    assert res["status"] == "fail"
    assert any("plaintext secret" in i for i in res["issues"])
    assert all(synthetic_ant not in i for i in res["issues"])


def test_agentskills_frontmatter_limits_enforced() -> None:
    errs, _ = validate_agentskills_frontmatter(
        {"name": "a" * 65, "description": "x" * 1025, "compatibility": "c" * 501},
        fallback_slug="valid-slug",
    )
    assert len(errs) == 3
    assert any("64" in e for e in errs)
    assert any("1024" in e for e in errs)
    assert any("500" in e for e in errs)

    ok_errs, ok_warns = validate_agentskills_frontmatter(
        {"name": "valid-slug", "description": "A clear valid agentskills.io description.", "compatibility": "Python 3.10+"},
        fallback_slug="valid-slug",
    )
    assert ok_errs == []
    assert ok_warns == []
