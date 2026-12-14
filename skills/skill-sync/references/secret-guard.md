# Secret Guard Rules (CWE-312 Safe)

`skill-sync` blocks plaintext secrets before writing to any harness config or pulling from an existing harness, and emits only static rule identifiers + key paths (never matched raw secret values):

- Blocked token patterns: `sk-...`, `sk-ant-...`, `sk_live_...`, `ghp_...`, `gho_...`, `github_pat_...`, `glpat-...`, `hf_...`, `AIza...`, `AKIA...`, `xox...`, PEM private keys.
- Blocked literal keys: any string >= 8 chars under keys matching `api_key`, `token`, `secret`, `password`, `auth`, `bearer`, `credential`.
- Allowed format: `${ENV_VAR}` or `${ENV_VAR:-fallback}`.
- Escape hatch (discouraged): `--allow-literals`.
