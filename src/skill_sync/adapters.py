"""Layer parsers & transpilers for Skills (SKILL.md/.mdc/OpenBot YAML), MCP (JSON/TOML), and Memory."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from skill_sync.config import PROTECTED_FILENAMES, SKIP_DIRS
from skill_sync.security import (
    find_plaintext_secrets_in_text,
    has_symlink_in_hierarchy,
    is_valid_skill_name,
    scan_mcp_config_for_secrets,
)

FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", re.DOTALL)
TOML_START_MARKER = "# >>> skill-sync:mcp:start (managed - do not hand-edit) >>>"
TOML_END_MARKER = "# <<< skill-sync:mcp:end <<<"
MEM_START = "<!-- skill-sync:memory:start -->"
MEM_END = "<!-- skill-sync:memory:end -->"


# ---------------------------------------------------------------------------
# Skills layer
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class SkillSpec:
    """Parsed canonical skill definition."""

    slug: str
    root: Path
    name: str
    description: str
    body: str
    tools: list[str] = field(default_factory=list)
    files: list[Path] = field(default_factory=list)


def parse_skill_md(text: str, fallback_slug: str) -> tuple[str, str, list[str], str, list[str]]:
    """Parse YAML frontmatter + markdown body from SKILL.md without external YAML libs."""
    normalized = text.replace("\r\n", "\n")
    warnings: list[str] = []
    match = FRONTMATTER_RE.match(normalized)
    if not match:
        warnings.append("missing YAML frontmatter (--- name / description ---)")
        return fallback_slug, "", [], normalized.strip(), warnings

    fm_raw, body = match.group(1), match.group(2).strip()
    meta: dict[str, str] = {}
    tools: list[str] = []
    in_tools = False
    for line in fm_raw.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if in_tools and stripped.startswith("- "):
            tools.append(stripped[2:].strip().strip('"').strip("'"))
            continue
        in_tools = False
        if ":" in line:
            key, val = line.split(":", 1)
            k, v = key.strip(), val.strip()
            if k == "tools":
                if v.startswith("[") and v.endswith("]"):
                    inner = v[1:-1].strip()
                    if inner:
                        tools.extend(x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip())
                elif not v:
                    in_tools = True
                else:
                    tools.append(v.strip('"').strip("'"))
            else:
                meta[k] = v.strip('"').strip("'")

    name = meta.get("name") or fallback_slug
    description = meta.get("description", "")
    if not meta.get("name"):
        warnings.append("frontmatter missing `name`")
    if not description:
        warnings.append("frontmatter missing `description`")
    elif len(description) < 12:
        warnings.append("frontmatter `description` is very short (<12 chars)")
    return name, description, tools, body, warnings


def collect_skill_files(skill_dir: Path) -> list[Path]:
    """Return sorted relative file paths inside a skill directory safe to sync."""
    out: list[Path] = []
    for p in sorted(skill_dir.rglob("*")):
        rel = p.relative_to(skill_dir)
        if not p.is_file() or rel.name in PROTECTED_FILENAMES or p.suffix == ".pyc":
            continue
        if set(rel.parts[:-1]) & SKIP_DIRS:
            continue
        out.append(rel)
    return out


def discover_skills(skills_dir: Path, only: tuple[str, ...] = ()) -> tuple[list[SkillSpec], list[str]]:
    """Discover and parse canonical skills under `skills_dir`."""
    specs: list[SkillSpec] = []
    errors: list[str] = []
    if not skills_dir.is_dir():
        return specs, errors

    candidates = sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))
    if only:
        wanted = set(only)
        found_names = {p.name for p in candidates}
        for missing in sorted(wanted - found_names):
            errors.append(f"requested skill not found: {missing}")
        candidates = [p for p in candidates if p.name in wanted]

    for skill_dir in candidates:
        slug = skill_dir.name
        if not is_valid_skill_name(slug):
            errors.append(f"invalid skill folder name: {slug!r} (use lowercase a-z, 0-9, -, _)")
            continue
        if skill_dir.is_symlink():
            errors.append(f"{slug}: symlinked source skill directory is not allowed")
            continue
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"{slug}: missing SKILL.md")
            continue
        files = collect_skill_files(skill_dir)
        if any(has_symlink_in_hierarchy(skill_dir / rel, stop_at=skills_dir) for rel in files):
            errors.append(f"{slug}: symlinked files inside source skill are not allowed")
            continue
        name, desc, tools, body, _ = parse_skill_md(skill_md.read_text(encoding="utf-8"), fallback_slug=slug)
        specs.append(SkillSpec(slug=slug, root=skill_dir, name=name, description=desc, body=body, tools=tools, files=files))
    return specs, errors


def lint_skills(skills_dir: Path) -> dict[str, object]:
    """Validate every skill under `skills_dir` for frontmatter, naming, and secrets."""
    issues: list[str] = []
    warnings: list[str] = []
    checked = 0
    if not skills_dir.is_dir():
        return {"status": "warn", "checked": 0, "issues": [], "warnings": [f"skills directory not found: {skills_dir}"]}

    for skill_dir in sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith(".")):
        slug = skill_dir.name
        checked += 1
        if not is_valid_skill_name(slug):
            issues.append(f"{slug}: invalid folder name")
            continue
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            issues.append(f"{slug}: missing SKILL.md")
            continue
        _, _, _, body, warns = parse_skill_md(skill_md.read_text(encoding="utf-8"), fallback_slug=slug)
        warnings.extend(f"{slug}: {w}" for w in warns)
        if not body:
            warnings.append(f"{slug}: SKILL.md body is empty")
        for rel in collect_skill_files(skill_dir):
            try:
                content = (skill_dir / rel).read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for hit in find_plaintext_secrets_in_text(content):
                issues.append(f"{slug}/{rel.as_posix()}: potential plaintext secret ({hit})")

    status = "fail" if issues else ("warn" if warnings else "pass")
    return {"status": status, "checked": checked, "issues": issues, "warnings": warnings}


def _yaml_scalar(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
    return f'"{escaped}"'


def render_cursor_mdc(spec: SkillSpec) -> str:
    """Transpile a canonical SkillSpec into a Cursor `.cursor/rules/<slug>.mdc` file."""
    desc = spec.description or f"Skill instructions for {spec.name}"
    return (
        "---\n"
        f"description: {_yaml_scalar(desc)}\n"
        "alwaysApply: false\n"
        "---\n"
        "<!-- Generated by skill-sync from canonical SKILL.md. Do not edit here. -->\n\n"
        + spec.body.rstrip()
        + "\n"
    )


def render_openbot_skills_yaml(specs: list[SkillSpec]) -> str:
    """Compile canonical skills into OpenBot (openbot.run) tenant `skills.yaml` format."""
    lines = [
        "# Generated by skill-sync for OpenBot (https://openbot.run).",
        "# Source of truth: canonical .agents/skills/*/SKILL.md",
        "skills:",
    ]
    if not specs:
        lines[-1] = "skills: []"
        return "\n".join(lines) + "\n"
    for spec in specs:
        title = spec.name.replace("-", " ").replace("_", " ").title()
        summary = spec.description or f"Procedural workflow for {title}."
        lines.append(f"  - slug: {spec.slug}")
        lines.append(f"    title: {_yaml_scalar(title)}")
        lines.append(f"    summary: {_yaml_scalar(summary)}")
        lines.append("    instructions: |-")
        for bl in (spec.body.splitlines() if spec.body else [summary]):
            lines.append(f"      {bl}" if bl else "")
        if spec.tools:
            lines.append("    tools:")
            for tool_ref in spec.tools:
                lines.append(f"      - {_yaml_scalar(tool_ref)}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------------------
# MCP tools layer
# ---------------------------------------------------------------------------


def load_canonical_mcp(mcp_file: Path, *, allow_literals: bool = False) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Load canonical MCP servers from `mcp.json` and enforce Secret Guard."""
    if not mcp_file.is_file():
        return {}, []
    try:
        raw = json.loads(mcp_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {}, [f"invalid JSON in {mcp_file}: {exc}"]
    if not isinstance(raw, dict):
        return {}, [f"expected JSON object in {mcp_file}"]
    servers = raw.get("mcpServers", raw)
    if not isinstance(servers, dict):
        return {}, [f"`mcpServers` in {mcp_file} must be a JSON object"]
    if not allow_literals:
        secret_errors = scan_mcp_config_for_secrets(servers, prefix="mcpServers")
        if secret_errors:
            return {}, [f"secret guard blocked MCP sync: {err}" for err in secret_errors]
    return {str(sid): cfg for sid, cfg in servers.items() if isinstance(cfg, dict)}, []


def merge_json_mcp(existing_text: str | None, servers: dict[str, dict[str, Any]], *, root_key: str = "mcpServers") -> str:
    """Idempotently merge `servers` into a JSON MCP config file while preserving unrelated keys."""
    doc: dict[str, Any] = {}
    if existing_text and existing_text.strip():
        try:
            loaded = json.loads(existing_text)
            if isinstance(loaded, dict):
                doc = loaded
        except json.JSONDecodeError:
            doc = {}
    current = doc.get(root_key)
    merged = dict(current) if isinstance(current, dict) else {}
    for sid, cfg in sorted(servers.items()):
        merged[sid] = cfg
    doc[root_key] = merged
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def _toml_str(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def merge_codex_toml_mcp(existing_text: str | None, servers: dict[str, dict[str, Any]]) -> str:
    """Update only the managed skill-sync MCP block inside `~/.codex/config.toml`."""
    lines = [TOML_START_MARKER]
    for sid, cfg in sorted(servers.items()):
        safe_id = sid if re.fullmatch(r"[A-Za-z0-9_-]+", sid) else _toml_str(sid)
        lines.append(f"[mcp_servers.{safe_id}]")
        if "url" in cfg:
            lines.append(f"url = {_toml_str(str(cfg['url']))}")
        if "command" in cfg:
            lines.append(f"command = {_toml_str(str(cfg['command']))}")
        if "args" in cfg and isinstance(cfg["args"], list):
            lines.append("args = [" + ", ".join(_toml_str(str(a)) for a in cfg["args"]) + "]")
        if "env" in cfg and isinstance(cfg["env"], dict) and cfg["env"]:
            lines.append(f"[mcp_servers.{safe_id}.env]")
            for ek, ev in sorted(cfg["env"].items()):
                lines.append(f"{ek} = {_toml_str(str(ev))}")
        lines.append("")
    lines.append(TOML_END_MARKER)
    block = "\n".join(lines)

    existing = (existing_text or "").replace("\r\n", "\n")
    pattern = re.compile(re.escape(TOML_START_MARKER) + r".*?" + re.escape(TOML_END_MARKER), re.DOTALL)
    if pattern.search(existing):
        return pattern.sub(block, existing, count=1).rstrip() + "\n"
    return (existing.rstrip() + "\n\n" + block + "\n") if existing.strip() else (block + "\n")


def render_openbot_mcp_json(servers: dict[str, dict[str, Any]]) -> str:
    """Render MCP servers in OpenBot Connections / custom-MCP compatible JSON format."""
    entries = []
    for sid, cfg in sorted(servers.items()):
        entry: dict[str, Any] = {
            "id": sid,
            "transport": "http" if "url" in cfg else "stdio",
            "scope": cfg.get("scope", "personal"),
        }
        if "url" in cfg:
            entry["url"] = cfg["url"]
        if "command" in cfg:
            entry["command"] = cfg["command"]
            entry["args"] = cfg.get("args", [])
        if "env" in cfg:
            entry["env"] = cfg["env"]
        entries.append(entry)
    payload = {
        "$schema": "https://openbot.run/schemas/mcp-servers.v1.json",
        "generatedBy": "skill-sync",
        "servers": entries,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


# ---------------------------------------------------------------------------
# Shared memory layer
# ---------------------------------------------------------------------------


def load_canonical_memory(memory_file: Path, *, allow_literals: bool = False) -> tuple[str | None, list[str]]:
    """Read canonical shared memory markdown and check for accidental secrets."""
    if not memory_file.is_file():
        return None, []
    text = memory_file.read_text(encoding="utf-8").replace("\r\n", "\n").strip()
    if not allow_literals:
        hits = find_plaintext_secrets_in_text(text)
        if hits:
            return None, [f"secret guard blocked memory sync ({memory_file}): detected {', '.join(hits)}"]
    return text, []


def merge_marked_markdown(existing_text: str | None, canonical_body: str, heading: str | None = None) -> str:
    """Inject or update the managed memory block without touching surrounding user notes."""
    block_lines = [MEM_START]
    if heading:
        block_lines.extend([heading, ""])
    block_lines.extend([canonical_body.strip(), MEM_END])
    block = "\n".join(block_lines)

    existing = (existing_text or "").replace("\r\n", "\n")
    pattern = re.compile(re.escape(MEM_START) + r".*?" + re.escape(MEM_END), re.DOTALL)
    if pattern.search(existing):
        return pattern.sub(block, existing, count=1).rstrip() + "\n"
    return (existing.rstrip() + "\n\n" + block + "\n") if existing.strip() else (block + "\n")


def render_cursor_memory_mdc(canonical_body: str) -> str:
    """Render shared memory as an `alwaysApply: true` Cursor `.mdc` rule file."""
    return (
        "---\n"
        'description: "Shared agent memory and workspace rules synced by skill-sync"\n'
        "alwaysApply: true\n"
        "---\n"
        f"{MEM_START}\n"
        f"{canonical_body.strip()}\n"
        f"{MEM_END}\n"
    )
