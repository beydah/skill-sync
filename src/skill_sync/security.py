"""Security guards: secret detection, symlink protection, and safe naming."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

SKILL_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
ENV_REF_RE = re.compile(r"^\$\{[A-Z0-9_]+(?::-[^}]*)?\}$")

# Common token/secret value patterns that must never be synced in plaintext.
SECRET_VALUE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("OpenAI / API key (sk-...)", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("Anthropic API key (sk-ant-...)", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("GitHub token (ghp_/gho_/github_pat_)", re.compile(r"\b(?:ghp|gho|ghu|ghs)_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("Google API key (AIza...)", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("AWS Access Key (AKIA...)", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token (xox...)", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("Private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)

SENSITIVE_KEY_RE = re.compile(
    r"(?:api[_-]?key|token|secret|password|passwd|auth|bearer|credential|private[_-]?key)",
    re.IGNORECASE,
)


def is_valid_skill_name(name: str) -> bool:
    """Return True if skill folder name is portable and free of traversal chars."""
    return bool(SKILL_NAME_RE.fullmatch(name))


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
    """Scan arbitrary text for known plaintext secret token formats."""
    findings: list[str] = []
    for label, pattern in SECRET_VALUE_PATTERNS:
        if pattern.search(text):
            findings.append(label)
    return findings


def scan_mcp_config_for_secrets(data: Any, prefix: str = "") -> list[str]:
    """Recursively scan an MCP config dict/list for hardcoded secrets.

    Allows `${ENV_VAR}` placeholders and empty strings. Flags known token
    prefixes anywhere and non-placeholder strings under sensitive env keys.
    """
    findings: list[str] = []
    if isinstance(data, dict):
        for k, v in data.items():
            key_path = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, str):
                stripped = v.strip()
                if not stripped or is_env_placeholder(stripped):
                    continue
                for label in find_plaintext_secrets_in_text(stripped):
                    findings.append(f"{key_path}: looks like {label}; replace with ${{ENV_VAR}}")
                if SENSITIVE_KEY_RE.search(str(k)) and len(stripped) >= 8 and not stripped.startswith(("http://", "https://", "/")):
                    msg = f"{key_path}: sensitive key holds a literal value; use ${{{str(k).upper()}}}"
                    if not any(f.startswith(f"{key_path}:") for f in findings):
                        findings.append(msg)
            else:
                findings.extend(scan_mcp_config_for_secrets(v, key_path))
    elif isinstance(data, list):
        for idx, item in enumerate(data):
            findings.extend(scan_mcp_config_for_secrets(item, f"{prefix}[{idx}]"))
    return findings
