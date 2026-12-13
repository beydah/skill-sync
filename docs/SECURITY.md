# Security Model

AI agent config files are high-value targets because they hold MCP credentials, shell instructions, and workspace paths. `skill-sync` enforces five defenses by default:

1. **Dry-run by default:** `skill-sync sync` only plans and prints changes. Disk writes require explicit `--apply`.
2. **Secret Guard:** Before syncing MCP configs or memory files, `security.py` scans for:
   - Known API token prefixes (`sk-...`, `sk-ant-...`, `ghp_...`, `gho_...`, `github_pat_...`, `AIza...`, `AKIA...`, `xox...`, private key PEM headers).
   - Literal values stored under sensitive env keys (`*API_KEY*`, `*TOKEN*`, `*SECRET*`, `*PASSWORD*`, `*AUTH*`).
   - Use `${ENV_VAR}` or `${ENV_VAR:-default}` placeholders instead. Plaintext values are blocked unless `--allow-literals` is explicitly passed.
3. **Symlink escape protection:** In default `copy` mode, `skill-sync` refuses to read from symlinked source skills or write through symlinked destinations.
4. **Scoped pruning:** `--prune` only deletes files inside actively synced skill directories and never deletes `LOCAL.md`, `CLAUDE.local.md`, `outputs/`, `state/`, or unrelated skills in the target harness folder.
5. **Non-destructive config merging:** User settings outside `mcpServers` (JSON), outside `# >>> skill-sync:mcp:start/end >>>` (Codex TOML), and outside `<!-- skill-sync:memory:start/end -->` (Markdown) are preserved intact.

## Reporting a Vulnerability

Please open a private security advisory on GitHub or contact the maintainer before public disclosure.
