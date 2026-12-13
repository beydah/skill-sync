"""Skill discovery, SKILL.md parsing/linting, and transpilers (Cursor .mdc, OpenBot skills.yaml)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from skill_sync.config import PROTECTED_FILENAMES, SKIP_DIRS
from skill_sync.security import (
    find_plaintext_secrets_in_text,
    has_symlink_in_hierarchy,
    is_valid_skill_name,
)

FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", re.DOTALL)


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
    """Parse YAML frontmatter + markdown body from SKILL.md without PyYAML.

    Returns: (name, description, tools, body, warnings)
    """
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
            k = key.strip()
            v = val.strip()
            if k == "tools":
                if v.startswith("[") and v.endswith("]"):
                    inner = v[1:-1].strip()
                    if inner:
                        tools.extend(
                            x.strip().strip('"').strip("'")
                            for x in inner.split(",")
                            if x.strip()
                        )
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
        if not p.is_file():
            continue
        if rel.name in PROTECTED_FILENAMES or p.suffix == ".pyc":
            continue
        if set(rel.parts[:-1]) & SKIP_DIRS:
            continue
        out.append(rel)
    return out


def discover_skills(
    skills_dir: Path,
    only: tuple[str, ...] = (),
) -> tuple[list[SkillSpec], list[str]]:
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

        text = skill_md.read_text(encoding="utf-8")
        name, desc, tools, body, _ = parse_skill_md(text, fallback_slug=slug)
        specs.append(
            SkillSpec(
                slug=slug,
                root=skill_dir,
                name=name,
                description=desc,
                body=body,
                tools=tools,
                files=files,
            )
        )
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
        text = skill_md.read_text(encoding="utf-8")
        _, _, _, body, warns = parse_skill_md(text, fallback_slug=slug)
        for w in warns:
            warnings.append(f"{slug}: {w}")
        if not body:
            warnings.append(f"{slug}: SKILL.md body is empty")
        for rel in collect_skill_files(skill_dir):
            fp = skill_dir / rel
            try:
                content = fp.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for secret_hit in find_plaintext_secrets_in_text(content):
                issues.append(f"{slug}/{rel.as_posix()}: potential plaintext secret ({secret_hit})")

    status = "fail" if issues else ("warn" if warnings else "pass")
    return {"status": status, "checked": checked, "issues": issues, "warnings": warnings}


def _yaml_scalar(value: str) -> str:
    """Safely quote a single-line YAML scalar."""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
    return f'"{escaped}"'


def render_cursor_mdc(spec: SkillSpec) -> str:
    """Transpile a canonical SkillSpec into a Cursor `.cursor/rules/<slug>.mdc` file."""
    desc = spec.description or f"Skill instructions for {spec.name}"
    header = (
        "---\n"
        f"description: {_yaml_scalar(desc)}\n"
        "alwaysApply: false\n"
        "---\n"
        "<!-- Generated by skill-sync from canonical SKILL.md. Do not edit here. -->\n\n"
    )
    return header + spec.body.rstrip() + "\n"


def render_openbot_skills_yaml(specs: list[SkillSpec]) -> str:
    """Compile canonical skills into OpenBot (openbot.run) tenant `skills.yaml` format.

    Matches CopilotKit/OpenBot's `skills.yaml` contract:
    slug, title, summary, instructions, and optional tools list.
    """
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
        body_lines = spec.body.splitlines() if spec.body else [summary]
        for bl in body_lines:
            lines.append(f"      {bl}" if bl else "")
        if spec.tools:
            lines.append("    tools:")
            for tool_ref in spec.tools:
                lines.append(f"      - {_yaml_scalar(tool_ref)}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
