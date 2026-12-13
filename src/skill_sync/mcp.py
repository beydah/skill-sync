"""Canonical MCP server config parsing, secret validation, and harness mergers."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from skill_sync.security import scan_mcp_config_for_secrets

TOML_START_MARKER = "# >>> skill-sync:mcp:start (managed - do not hand-edit) >>>"
TOML_END_MARKER = "# <<< skill-sync:mcp:end <<<"


def load_canonical_mcp(
    mcp_file: Path,
    *,
    allow_literals: bool = False,
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Load canonical MCP server definitions from `mcp.json`.

    Supports both `{"mcpServers": {...}}` and flat `{server_id: {...}}` shapes.
    Blocks plaintext secrets unless `allow_literals=True`.
    """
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

    cleaned: dict[str, dict[str, Any]] = {}
    for sid, cfg in servers.items():
        if isinstance(cfg, dict):
            cleaned[str(sid)] = cfg
    return cleaned, []


def merge_json_mcp(
    existing_text: str | None,
    servers: dict[str, dict[str, Any]],
    *,
    root_key: str = "mcpServers",
) -> str:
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
    if not isinstance(current, dict):
        current = {}
    merged = dict(current)
    for sid, cfg in sorted(servers.items()):
        merged[sid] = cfg
    doc[root_key] = merged
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def _toml_str(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _render_codex_toml_block(servers: dict[str, dict[str, Any]]) -> str:
    """Render canonical MCP servers as Codex `[mcp_servers.<id>]` TOML tables."""
    lines = [TOML_START_MARKER]
    for sid, cfg in sorted(servers.items()):
        safe_id = sid if re.fullmatch(r"[A-Za-z0-9_-]+", sid) else _toml_str(sid)
        lines.append(f"[mcp_servers.{safe_id}]")
        if "url" in cfg:
            lines.append(f"url = {_toml_str(str(cfg['url']))}")
        if "command" in cfg:
            lines.append(f"command = {_toml_str(str(cfg['command']))}")
        if "args" in cfg and isinstance(cfg["args"], list):
            arr = ", ".join(_toml_str(str(a)) for a in cfg["args"])
            lines.append(f"args = [{arr}]")
        if "env" in cfg and isinstance(cfg["env"], dict) and cfg["env"]:
            lines.append(f"[mcp_servers.{safe_id}.env]")
            for ek, ev in sorted(cfg["env"].items()):
                lines.append(f"{ek} = {_toml_str(str(ev))}")
        lines.append("")
    lines.append(TOML_END_MARKER)
    return "\n".join(lines)


def merge_codex_toml_mcp(existing_text: str | None, servers: dict[str, dict[str, Any]]) -> str:
    """Update only the managed skill-sync MCP block inside `~/.codex/config.toml`."""
    block = _render_codex_toml_block(servers)
    existing = (existing_text or "").replace("\r\n", "\n")
    pattern = re.compile(
        re.escape(TOML_START_MARKER) + r".*?" + re.escape(TOML_END_MARKER),
        re.DOTALL,
    )
    if pattern.search(existing):
        updated = pattern.sub(block, existing, count=1)
        return updated.rstrip() + "\n"
    if not existing.strip():
        return block + "\n"
    return existing.rstrip() + "\n\n" + block + "\n"


def render_openbot_mcp_json(servers: dict[str, dict[str, Any]]) -> str:
    """Render MCP servers in OpenBot Connections / custom-MCP compatible JSON format."""
    entries = []
    for sid, cfg in sorted(servers.items()):
        transport = "http" if "url" in cfg else "stdio"
        entry: dict[str, Any] = {
            "id": sid,
            "transport": transport,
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
