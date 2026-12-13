"""Harness registry for Claude Code, Codex, Cursor, Antigravity, and OpenBot."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class HarnessPaths:
    """Resolved target paths for a single AI coding harness."""

    id: str
    display_name: str
    detect_dir: Path
    skills_dir: Path
    mcp_file: Path
    memory_file: Path
    mcp_format: str  # "json", "codex_toml", "openbot_json"
    skills_format: str  # "dir", "dir_and_mdc", "openbot_yaml"
    cursor_rules_dir: Path | None = None
    openbot_skills_yaml: Path | None = None


def resolve_harness(
    harness_id: str,
    home: Path,
    project_dir: Path | None = None,
    openbot_dir: Path | None = None,
) -> HarnessPaths:
    """Return canonical target paths for `harness_id` (global or project-scoped)."""
    hid = harness_id.lower().strip()
    if hid == "claude":
        if project_dir is not None:
            return HarnessPaths(
                id="claude",
                display_name="Claude Code",
                detect_dir=home / ".claude",
                skills_dir=project_dir / ".claude" / "skills",
                mcp_file=project_dir / ".mcp.json",
                memory_file=project_dir / "CLAUDE.md",
                mcp_format="json",
                skills_format="dir",
            )
        return HarnessPaths(
            id="claude",
            display_name="Claude Code",
            detect_dir=home / ".claude",
            skills_dir=home / ".claude" / "skills",
            mcp_file=home / ".claude.json",
            memory_file=home / ".claude" / "CLAUDE.md",
            mcp_format="json",
            skills_format="dir",
        )

    if hid == "codex":
        if project_dir is not None:
            return HarnessPaths(
                id="codex",
                display_name="OpenAI Codex",
                detect_dir=home / ".codex",
                skills_dir=project_dir / ".codex" / "skills",
                mcp_file=project_dir / ".codex" / "config.toml",
                memory_file=project_dir / "AGENTS.md",
                mcp_format="codex_toml",
                skills_format="dir",
            )
        return HarnessPaths(
            id="codex",
            display_name="OpenAI Codex",
            detect_dir=home / ".codex",
            skills_dir=home / ".codex" / "skills",
            mcp_file=home / ".codex" / "config.toml",
            memory_file=home / ".codex" / "AGENTS.md",
            mcp_format="codex_toml",
            skills_format="dir",
        )

    if hid == "cursor":
        base = project_dir / ".cursor" if project_dir is not None else home / ".cursor"
        return HarnessPaths(
            id="cursor",
            display_name="Cursor",
            detect_dir=home / ".cursor",
            skills_dir=base / "skills",
            mcp_file=base / "mcp.json",
            memory_file=base / "rules" / "shared-memory.mdc",
            mcp_format="json",
            skills_format="dir_and_mdc",
            cursor_rules_dir=base / "rules",
        )

    if hid == "antigravity":
        if project_dir is not None:
            return HarnessPaths(
                id="antigravity",
                display_name="Google Antigravity",
                detect_dir=home / ".gemini" / "antigravity",
                skills_dir=project_dir / ".agents" / "skills",
                mcp_file=project_dir / ".agents" / "mcp_config.json",
                memory_file=project_dir / ".agents" / "rules" / "shared-memory.md",
                mcp_format="json",
                skills_format="dir",
            )
        return HarnessPaths(
            id="antigravity",
            display_name="Google Antigravity",
            detect_dir=home / ".gemini" / "antigravity",
            skills_dir=home / ".gemini" / "antigravity" / "skills",
            mcp_file=home / ".gemini" / "config" / "mcp_config.json",
            memory_file=home / ".gemini" / "GEMINI.md",
            mcp_format="json",
            skills_format="dir",
        )

    if hid == "openbot":
        ob_root = openbot_dir if openbot_dir is not None else (
            project_dir / ".openbot" if project_dir is not None else home / ".openbot"
        )
        return HarnessPaths(
            id="openbot",
            display_name="OpenBot (openbot.run)",
            detect_dir=ob_root,
            skills_dir=ob_root / "skills",
            mcp_file=ob_root / "mcp-servers.json",
            memory_file=ob_root / "memory.md",
            mcp_format="openbot_json",
            skills_format="openbot_yaml",
            openbot_skills_yaml=ob_root / "skills.yaml",
        )

    raise ValueError(
        f"unknown harness: {harness_id!r} (expected one of: claude, codex, cursor, antigravity, openbot)"
    )
