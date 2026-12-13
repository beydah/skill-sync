# Shared Engineering Memory

- Prefer small, reviewable diffs backed by automated tests.
- Never hardcode credentials, tokens, or `.env` values; use `${ENV_VAR}` references.
- Keep machine-specific or repo-specific skill overrides inside `LOCAL.md`.
