# Secret Guard Rules

`skill-sync` blocks plaintext secrets before writing to any harness config:

- Blocked token patterns: `sk-...`, `sk-ant-...`, `ghp_...`, `gho_...`, `github_pat_...`, `AIza...`, `AKIA...`, `xox...`, PEM private keys.
- Blocked literal keys: any string >= 8 chars under keys matching `api_key`, `token`, `secret`, `password`, `auth`, `bearer`, `credential`.
- Allowed format: `${ENV_VAR}` or `${ENV_VAR:-fallback}`.
- Escape hatch (discouraged): `--allow-literals`.
