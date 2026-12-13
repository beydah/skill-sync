# OpenBot (`openbot.run`) Schema Contract

CopilotKit OpenBot tenant packages declare procedural skills in `skills.yaml` with:

- `slug`: lowercase portable identifier matching the skill directory name.
- `title`: human-readable title derived from `name`.
- `summary`: one-line description from `SKILL.md` YAML frontmatter.
- `instructions`: Markdown body instructions.
- `tools`: optional `<serverId>/<toolName>` grants declared in frontmatter `tools:`.

Target a custom OpenBot tenant folder with `--openbot-dir /path/to/tenant`.
