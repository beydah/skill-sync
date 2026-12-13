"""Configuration discovery and canonical source resolution."""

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
        """Locate canonical skills folder under source_root."""
        for candidate in (
            self.source_root / ".agents" / "skills",
            self.source_root / "skills",
        ):
            if candidate.is_dir():
                return candidate
        return self.source_root / ".agents" / "skills"

    @property
    def mcp_file(self) -> Path:
        """Locate canonical MCP servers manifest under source_root."""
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
        """Locate canonical shared memory / rules file under source_root."""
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
            sec_name = line[1:-1].strip()
            section = result.setdefault(sec_name, {})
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
