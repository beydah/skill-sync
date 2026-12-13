# Troubleshooting

- **Secret guard blocked MCP sync:** Replace the hardcoded value in `.agents/mcp.json` with `"${MY_API_KEY}"` and export `MY_API_KEY` in your shell profile.
- **Symlink fallback warning on Windows:** Enable Windows Developer Mode or keep default `--mode copy`.
- **Skill not discovered:** Ensure folder name is lowercase `[a-z0-9_-]` and contains `SKILL.md`.
- **Preserving machine-specific tweaks:** Put local rules in `LOCAL.md` next to `SKILL.md`; `skill-sync` never copies or prunes `LOCAL.md`.
