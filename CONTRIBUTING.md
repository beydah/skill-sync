# Contributing to `skill-sync`

Contributions, bug reports, and new harness adapters are welcome!

## Local Setup

```bash
git clone https://github.com/beydah/skill-sync.git
cd skill-sync
pip install -e ".[dev]"
pytest -v
```

## Guidelines

1. **Zero runtime dependencies:** Keep `src/skill_sync/` strictly Python 3.10+ standard library.
2. **Dry-run & idempotency:** Every sync adapter must be pure during `build_plan()` and produce 0 pending changes on a second run.
3. **Never touch real `$HOME` in tests:** Use the `fake_home` and `source_repo` fixtures in `tests/conftest.py`.
4. **Preserve user state:** Never clobber unrelated JSON keys, TOML tables, Markdown notes, or `LOCAL.md` overrides.
