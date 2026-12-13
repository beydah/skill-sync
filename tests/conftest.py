"""Shared pytest fixtures for skill-sync."""

from __future__ import annotations

import json
from pathlib import Path

import pytest


@pytest.fixture()
def fake_home(tmp_path: Path) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    return home


@pytest.fixture()
def source_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "canonical"
    skill_dir = repo / ".agents" / "skills" / "code-review"
    (skill_dir / "references").mkdir(parents=True)
    (skill_dir / "outputs").mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: code-review\n"
        "description: Systematic pre-merge code review covering correctness, security, and tests.\n"
        "tools:\n"
        "  - github/get_pull_request\n"
        "  - github/list_pull_request_files\n"
        "---\n\n"
        "# Code Review\n\n"
        "Check edge cases, security boundaries, and tests.\n",
        encoding="utf-8",
    )
    (skill_dir / "references" / "checklist.md").write_text("- Check tests\n", encoding="utf-8")
    (skill_dir / "LOCAL.md").write_text("# Private local override\n", encoding="utf-8")
    (skill_dir / "outputs" / "scratch.txt").write_text("should never sync\n", encoding="utf-8")

    mcp_path = repo / ".agents" / "mcp.json"
    mcp_path.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "github": {
                        "command": "npx",
                        "args": ["-y", "@modelcontextprotocol/server-github"],
                        "env": {"GITHUB_TOKEN": "${GITHUB_TOKEN}"},
                    },
                    "docs": {
                        "url": "https://docs.example.com/mcp",
                    },
                }
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    mem_dir = repo / ".agents" / "memory"
    mem_dir.mkdir(parents=True)
    (mem_dir / "MEMORY.md").write_text(
        "# Shared Rules\n\n- Always run tests before commit.\n- Never leak credentials.\n",
        encoding="utf-8",
    )
    return repo
