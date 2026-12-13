"""Canonical shared memory / instructions synchronization across AI harnesses."""

from __future__ import annotations

import re
from pathlib import Path

from skill_sync.security import find_plaintext_secrets_in_text

MEM_START = "<!-- skill-sync:memory:start -->"
MEM_END = "<!-- skill-sync:memory:end -->"


def load_canonical_memory(
    memory_file: Path,
    *,
    allow_literals: bool = False,
) -> tuple[str | None, list[str]]:
    """Read canonical shared memory markdown and check for accidental secrets."""
    if not memory_file.is_file():
        return None, []
    text = memory_file.read_text(encoding="utf-8").replace("\r\n", "\n").strip()
    if not allow_literals:
        hits = find_plaintext_secrets_in_text(text)
        if hits:
            return None, [
                f"secret guard blocked memory sync ({memory_file}): detected {', '.join(hits)}"
            ]
    return text, []


def merge_marked_markdown(existing_text: str | None, canonical_body: str, heading: str | None = None) -> str:
    """Inject or update the managed memory block without touching surrounding user notes."""
    block_lines = [MEM_START]
    if heading:
        block_lines.append(heading)
        block_lines.append("")
    block_lines.append(canonical_body.strip())
    block_lines.append(MEM_END)
    block = "\n".join(block_lines)

    existing = (existing_text or "").replace("\r\n", "\n")
    pattern = re.compile(re.escape(MEM_START) + r".*?" + re.escape(MEM_END), re.DOTALL)
    if pattern.search(existing):
        return pattern.sub(block, existing, count=1).rstrip() + "\n"
    if not existing.strip():
        return block + "\n"
    return existing.rstrip() + "\n\n" + block + "\n"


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
