"""Configuration discovery, skill-sync.toml loading, and 5-harness path registry."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 fallback
    tomllib = None  # type: ignore[assignment]


DEFAULT_HARNESSES: tuple[str, ...] = (
    "claude",
    "codex",
    "cursor",
    "antigravity",
    "openbot",
)

DEFAULT_LAYERS: tuple[str, ...] = ("skills", "mcp", "memory")

SKIP_DIRS: frozenset[str] = frozenset(
    {
        "outputs",
        "state",
        "__pycache__",
        ".pytest_cache",
        "node_modules",
        ".git",
        ".venv",
    }
)

PROTECTED_FILENAMES: frozenset[str] = frozenset({"LOCAL.md", "CLAUDE.local.md"})


@dataclass(slots=True)
class SyncConfig:
    """Resolved runtime configuration for a skill-sync run."""

    source_root: Path
    home: Path
    project_dir: Path | None = None
    openbot_dir: Path | None = None
    harnesses: tuple[str, ...] = DEFAULT_HARNESSES
    layers: tuple[str, ...] = DEFAULT_LAYERS
    mode: str = "copy"  # "copy" or "symlink"
    apply: bool = False
    prune: bool = False
    allow_literals: bool = False
    only_skills: tuple[str, ...] = ()
    extra_targets: dict[str, Path] = field(default_factory=dict)

    @property
    def skills_dir(self) -> Path:
        for candidate in (
            self.source_root / ".agents" / "skills",
            self.source_root / "skills",
        ):
            if candidate.is_dir():
                return candidate
        return self.source_root / ".agents" / "skills"

    @property
    def mcp_file(self) -> Path:
        for candidate in (
            self.source_root / ".agents" / "mcp.json",
            self.source_root / "mcp.json",
            self.source_root / ".mcp.json",
        ):
            if candidate.is_file():
                return candidate
        return self.source_root / ".agents" / "mcp.json"

    @property
    def memory_file(self) -> Path:
        for candidate in (
            self.source_root / ".agents" / "memory" / "MEMORY.md",
            self.source_root / "memory" / "MEMORY.md",
            self.source_root / ".agents" / "MEMORY.md",
            self.source_root / "MEMORY.md",
            self.source_root / "AGENTS.md",
        ):
            if candidate.is_file():
                return candidate
        return self.source_root / ".agents" / "memory" / "MEMORY.md"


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
        ob_root = (
            openbot_dir
            if openbot_dir is not None
            else (project_dir / ".openbot" if project_dir is not None else home / ".openbot")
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


def _parse_simple_toml(text: str) -> dict[str, Any]:
    """Minimal fallback TOML parser for flat key/value & list tables on Python 3.10."""
    if tomllib is not None:
        return tomllib.loads(text)
    result: dict[str, Any] = {}
    section = result
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            section = result.setdefault(line[1:-1].strip(), {})
            continue
        if "=" not in line:
            continue
        k, v = [p.strip() for p in line.split("=", 1)]
        if v.startswith("[") and v.endswith("]"):
            inner = v[1:-1].strip()
            section[k] = (
                [item.strip().strip('"').strip("'") for item in inner.split(",") if item.strip()]
                if inner
                else []
            )
        elif v.lower() in ("true", "false"):
            section[k] = v.lower() == "true"
        else:
            section[k] = v.strip('"').strip("'")
    return result


def load_manifest(source_root: Path) -> dict[str, Any]:
    """Load optional `skill-sync.toml` from source_root if present."""
    manifest = source_root / "skill-sync.toml"
    if not manifest.is_file():
        return {}
    return _parse_simple_toml(manifest.read_text(encoding="utf-8"))
