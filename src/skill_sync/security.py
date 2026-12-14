"""Security guards (CWE-312 redacted secret scan, agentskills.io lint, symlink/name checks) & SHA-256 diff utils."""

from __future__ import annotations

import difflib
import hashlib
import re
from pathlib import Path
from typing import Any

SKILL_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
AGENTSKILLS_NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
ENV_REF_RE = re.compile(r"^\$\{[A-Z0-9_]+(?::-[^}]*)?\}$")

AGENTSKILLS_NAME_MAX = 64
AGENTSKILLS_DESC_MAX = 1024
AGENTSKILLS_COMPAT_MAX = 500

SECRET_VALUE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("openai-api-key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("anthropic-api-key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("stripe-live-key", re.compile(r"\bsk_live_[A-Za-z0-9]{16,}\b")),
    (
        "github-token",
        re.compile(r"\b(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    ),
    ("gitlab-token", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b")),
    ("huggingface-token", re.compile(r"\bhf_[A-Za-z0-9]{20,}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)

SENSITIVE_KEY_RE = re.compile(
    r"(?:api[_-]?key|token|secret|password|passwd|auth|bearer|credential|private[_-]?key)",
    re.IGNORECASE,
)


def is_valid_skill_name(name: str) -> bool:
    """Return True if skill folder name is portable and free of traversal chars."""
    return bool(SKILL_NAME_RE.fullmatch(name))


def validate_agentskills_frontmatter(
    meta: dict[str, str],
    fallback_slug: str,
) -> tuple[list[str], list[str]]:
    """Validate SKILL.md frontmatter against the open agentskills.io specification.

    Returns (errors, warnings). Never includes raw secret values.
    """
    errors: list[str] = []
    warnings: list[str] = []

    raw_name = meta.get("name", "").strip()
    if not raw_name:
        warnings.append("frontmatter missing `name`")
    else:
        if len(raw_name) > AGENTSKILLS_NAME_MAX:
            errors.append(f"frontmatter `name` exceeds {AGENTSKILLS_NAME_MAX} chars (agentskills.io spec)")
        elif not is_valid_skill_name(raw_name):
            errors.append("frontmatter `name` must be lowercase alphanumeric with hyphens/underscores")
        elif not AGENTSKILLS_NAME_RE.fullmatch(raw_name) or "--" in raw_name:
            warnings.append("frontmatter `name` should use lowercase a-z, 0-9, and single hyphens (agentskills.io)")
        if raw_name != fallback_slug:
            warnings.append(f"frontmatter `name` ({raw_name}) differs from folder slug ({fallback_slug})")

    desc = meta.get("description", "").strip()
    if not desc:
        warnings.append("frontmatter missing `description`")
    elif len(desc) < 12:
        warnings.append("frontmatter `description` is very short (<12 chars)")
    elif len(desc) > AGENTSKILLS_DESC_MAX:
        errors.append(f"frontmatter `description` exceeds {AGENTSKILLS_DESC_MAX} chars (agentskills.io spec)")

    compat = meta.get("compatibility", "").strip()
    if compat and len(compat) > AGENTSKILLS_COMPAT_MAX:
        errors.append(f"frontmatter `compatibility` exceeds {AGENTSKILLS_COMPAT_MAX} chars (agentskills.io spec)")

    return errors, warnings


def has_symlink_in_hierarchy(path: Path, stop_at: Path | None = None) -> bool:
    """Return True if `path` or any parent up to `stop_at` is a symlink."""
    if path.is_symlink():
        return True
    for parent in path.parents:
        if stop_at is not None and parent == stop_at:
            break
        if parent.is_symlink():
            return True
    return False


def is_env_placeholder(value: str) -> bool:
    """Return True if string is a safe `${ENV_VAR}` placeholder."""
    return bool(ENV_REF_RE.fullmatch(value.strip()))


def find_plaintext_secrets_in_text(text: str) -> list[str]:
    """Scan arbitrary text and return ONLY static rule identifiers (CWE-312 safe)."""
    return [rule_id for rule_id, pattern in SECRET_VALUE_PATTERNS if pattern.search(text) is not None]


def _is_literal_sensitive_value(key_name: str, raw_val: str) -> bool:
    """Pure boolean predicate checking if a sensitive key holds a non-placeholder literal."""
    stripped = raw_val.strip()
    if not stripped or is_env_placeholder(stripped):
        return False
    if not SENSITIVE_KEY_RE.search(key_name):
        return False
    return len(stripped) >= 8 and not stripped.startswith(("http://", "https://", "/"))


def scan_mcp_config_for_secrets(data: Any, prefix: str = "") -> list[str]:
    """Recursively scan an MCP config dict/list for hardcoded secrets (CWE-312 safe).

    Never echoes matched secret strings or literal values into findings.
    """
    findings: list[str] = []
    if isinstance(data, dict):
        for k, v in data.items():
            key_name = str(k)
            key_path = f"{prefix}.{key_name}" if prefix else key_name
            if isinstance(v, str):
                stripped = v.strip()
                if not stripped or is_env_placeholder(stripped):
                    continue
                matched_rules = find_plaintext_secrets_in_text(stripped)
                for rule_id in matched_rules:
                    findings.append(f"{key_path}: matched prohibited pattern [{rule_id}]; replace with ${{ENV_VAR}}")
                if not matched_rules and _is_literal_sensitive_value(key_name, stripped):
                    findings.append(f"{key_path}: sensitive key holds a literal value; use ${{ENV_VAR}}")
            else:
                findings.extend(scan_mcp_config_for_secrets(v, key_path))
    elif isinstance(data, list):
        for idx, item in enumerate(data):
            findings.extend(scan_mcp_config_for_secrets(item, f"{prefix}[{idx}]"))
    return findings


def sha256_bytes(data: bytes) -> str:
    """Return hex SHA-256 digest of raw bytes."""
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    """Return hex SHA-256 digest of UTF-8 text normalized to LF."""
    return sha256_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def sha256_file(path: Path) -> str:
    """Return hex SHA-256 digest of a file on disk (text normalized to LF if UTF-8)."""
    raw = path.read_bytes()
    try:
        return sha256_text(raw.decode("utf-8"))
    except UnicodeDecodeError:
        return sha256_bytes(raw)


def unified_diff_text(
    existing: str,
    desired: str,
    from_label: str = "target",
    to_label: str = "canonical",
    max_lines: int = 80,
) -> str:
    """Return a compact unified diff between two UTF-8 strings."""
    a = existing.replace("\r\n", "\n").splitlines(keepends=True)
    b = desired.replace("\r\n", "\n").splitlines(keepends=True)
    lines = list(difflib.unified_diff(a, b, fromfile=from_label, tofile=to_label, n=2))
    if len(lines) > max_lines:
        omitted = len(lines) - max_lines
        lines = lines[:max_lines] + [f"... ({omitted} more lines omitted)\n"]
    return "".join(lines)
