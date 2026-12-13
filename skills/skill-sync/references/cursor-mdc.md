# Cursor `.mdc` Transpilation

For every canonical skill `<slug>/SKILL.md`, `skill-sync` writes:

1. Full skill folder copy at `.cursor/skills/<slug>/`
2. Native Cursor rule at `.cursor/rules/skill-<slug>.mdc` with YAML frontmatter:
   - `description`: copied from `SKILL.md` frontmatter
   - `alwaysApply: false` (invoked semantically or explicitly)

Shared memory (`MEMORY.md`) compiles to `.cursor/rules/shared-memory.mdc` with `alwaysApply: true`.
