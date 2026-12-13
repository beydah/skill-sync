"""SHA-256 hashing and unified diff utilities for drift detection."""

from __future__ import annotations

import difflib
import hashlib
from pathlib import Path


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
        text = raw.decode("utf-8")
        return sha256_text(text)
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
