"""Configuration discovery, skill-sync.toml loading, and 10-harness path registry."""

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
    "copilot",
    "windsurf",
    "opencode",
    "gemini",
    "cline",
)

HARNESS_ALIASES: dict[str, str] = {
    "claude-code": "claude",
    "openai-codex": "codex",
    "google-antigravity": "antigravity",
    "github-copilot": "copilot",
    "vscode": "copilot",
    "codeium": "windsurf",
    "gemini-cli": "gemini",
}

DEFAULT_LAYERS: tuple[str, ...] = ("skills", "mcp", "memory")
LOCKFILE_NAME: str = "skill-sync.lock.json"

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
    lock: bool = False
    strict: bool = False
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

    @property
    def lockfile_path(self) -> Path:
        return self.source_root / LOCKFILE_NAME


@dataclass(frozen=True, slots=True)
class HarnessPaths:
    """Resolved target paths for a single AI coding harness."""

    id: str
    display_name: str
    detect_dir: Path
    skills_dir: Path
    mcp_file: Path
    memory_file: Path
    mcp_format: str  # "json", "codex_toml", "openbot_json", "vscode_json", "windsurf_json", "opencode_json"
    skills_format: str  # "dir", "dir_and_mdc", "dir_and_windsurf", "openbot_yaml"
    rules_dir: Path | None = None
    openbot_skills_yaml: Path | None = None

    @property
    def cursor_rules_dir(self) -> Path | None:
        """Backward-compatible alias for rules_dir."""
        return self.rules_dir


def normalize_harness_id(raw_id: str) -> str:
    """Normalize a harness identifier or friendly alias to its canonical ID."""
    cleaned = raw_id.lower().strip()
    return HARNESS_ALIASES.get(cleaned, cleaned)


def resolve_harness(
    harness_id: str,
    home: Path,
    project_dir: Path | None = None,
    openbot_dir: Path | None = None,
) -> HarnessPaths:
    """Return canonical target paths for `harness_id` (global or project-scoped)."""
    hid = normalize_harness_id(harness_id)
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
            rules_dir=base / "rules",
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

    if hid == "copilot":
        if project_dir is not None:
            return HarnessPaths(
                id="copilot",
                display_name="GitHub Copilot",
                detect_dir=home / ".copilot",
                skills_dir=project_dir / ".github" / "skills",
                mcp_file=project_dir / ".vscode" / "mcp.json",
                memory_file=project_dir / ".github" / "copilot-instructions.md",
                mcp_format="vscode_json",
                skills_format="dir",
            )
        return HarnessPaths(
            id="copilot",
            display_name="GitHub Copilot",
            detect_dir=home / ".copilot",
            skills_dir=home / ".copilot" / "skills",
            mcp_file=home / ".copilot" / "mcp-config.json",
            memory_file=home / ".copilot" / "copilot-instructions.md",
            mcp_format="vscode_json",
            skills_format="dir",
        )

    if hid == "windsurf":
        if project_dir is not None:
            return HarnessPaths(
                id="windsurf",
                display_name="Windsurf (Cascade)",
                detect_dir=home / ".codeium" / "windsurf",
                skills_dir=project_dir / ".windsurf" / "skills",
                mcp_file=project_dir / ".windsurf" / "mcp_config.json",
                memory_file=project_dir / ".windsurf" / "rules" / "shared-memory.md",
                mcp_format="windsurf_json",
                skills_format="dir_and_windsurf",
                rules_dir=project_dir / ".windsurf" / "rules",
            )
        ws_root = home / ".codeium" / "windsurf"
        return HarnessPaths(
            id="windsurf",
            display_name="Windsurf (Cascade)",
            detect_dir=ws_root,
            skills_dir=ws_root / "skills",
            mcp_file=ws_root / "mcp_config.json",
            memory_file=ws_root / "memories" / "global_rules.md",
            mcp_format="windsurf_json",
            skills_format="dir_and_windsurf",
            rules_dir=ws_root / "rules",
        )

    if hid == "opencode":
        if project_dir is not None:
            return HarnessPaths(
                id="opencode",
                display_name="OpenCode",
                detect_dir=home / ".config" / "opencode",
                skills_dir=project_dir / ".opencode" / "skills",
                mcp_file=project_dir / "opencode.json",
                memory_file=project_dir / "AGENTS.md",
                mcp_format="opencode_json",
                skills_format="dir",
            )
        oc_root = home / ".config" / "opencode"
        return HarnessPaths(
            id="opencode",
            display_name="OpenCode",
            detect_dir=oc_root,
            skills_dir=oc_root / "skills",
            mcp_file=oc_root / "opencode.json",
            memory_file=oc_root / "AGENTS.md",
            mcp_format="opencode_json",
            skills_format="dir",
        )

    if hid == "gemini":
        if project_dir is not None:
            return HarnessPaths(
                id="gemini",
                display_name="Gemini CLI",
                detect_dir=home / ".gemini",
                skills_dir=project_dir / ".gemini" / "skills",
                mcp_file=project_dir / ".gemini" / "settings.json",
                memory_file=project_dir / "GEMINI.md",
                mcp_format="json",
                skills_format="dir",
            )
        return HarnessPaths(
            id="gemini",
            display_name="Gemini CLI",
            detect_dir=home / ".gemini",
            skills_dir=home / ".gemini" / "skills",
            mcp_file=home / ".gemini" / "settings.json",
            memory_file=home / ".gemini" / "GEMINI.md",
            mcp_format="json",
            skills_format="dir",
        )

    if hid == "cline":
        if project_dir is not None:
            return HarnessPaths(
                id="cline",
                display_name="Cline",
                detect_dir=home / ".cline",
                skills_dir=project_dir / ".cline" / "skills",
                mcp_file=project_dir / ".cline" / "cline_mcp_settings.json",
                memory_file=project_dir / ".clinerules" / "shared-memory.md",
                mcp_format="json",
                skills_format="dir",
            )
        return HarnessPaths(
            id="cline",
            display_name="Cline",
            detect_dir=home / ".cline",
            skills_dir=home / ".cline" / "skills",
            mcp_file=home / ".cline" / "cline_mcp_settings.json",
            memory_file=home / ".cline" / "rules" / "shared-memory.md",
            mcp_format="json",
            skills_format="dir",
        )

    supported = ", ".join(DEFAULT_HARNESSES)
    raise ValueError(f"unknown harness: {harness_id!r} (expected one of: {supported}, or 'all' / 'installed')")


def detect_installed_harnesses(
    home: Path,
    project_dir: Path | None = None,
    openbot_dir: Path | None = None,
) -> tuple[str, ...]:
    """Return canonical IDs of harnesses detected on the local machine (or workspace)."""
    found: list[str] = []
    for hid in DEFAULT_HARNESSES:
        hp = resolve_harness(hid, home=home, project_dir=project_dir, openbot_dir=openbot_dir)
        is_present = hp.detect_dir.exists()
        if not is_present and project_dir is not None:
            proj_parent = hp.skills_dir.parent
            if proj_parent != project_dir and proj_parent.exists():
                is_present = True
            elif hp.memory_file.exists():
                is_present = True
        if is_present:
            found.append(hid)
    return tuple(found)


def expand_harness_selection(
    raw: tuple[str, ...],
    *,
    home: Path,
    project_dir: Path | None = None,
    openbot_dir: Path | None = None,
) -> tuple[tuple[str, ...], list[str]]:
    """Expand 'all', 'installed', and aliases into a deduplicated tuple of harness IDs."""
    expanded: list[str] = []
    warnings: list[str] = []
    seen: set[str] = set()

    def _add(hid: str) -> None:
        if hid not in seen:
            seen.add(hid)
            expanded.append(hid)

    for token in raw:
        cleaned = token.lower().strip()
        if not cleaned:
            continue
        if cleaned == "all":
            for hid in DEFAULT_HARNESSES:
                _add(hid)
        elif cleaned == "installed":
            detected = detect_installed_harnesses(home=home, project_dir=project_dir, openbot_dir=openbot_dir)
            if not detected:
                warnings.append("no installed harnesses detected under home/project; nothing to target")
            for hid in detected:
                _add(hid)
        else:
            _add(normalize_harness_id(cleaned))

    return tuple(expanded), warnings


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
            parts = [p.strip().strip('"').strip("'") for p in line[1:-1].split(".") if p.strip()]
            curr = result
            for part in parts:
                curr = curr.setdefault(part, {})
            section = curr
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
