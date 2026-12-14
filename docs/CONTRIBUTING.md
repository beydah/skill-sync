# Contributing to `skill-sync`

Contributions, bug reports, and harness transpiler improvements are welcome.

## Local Setup

```bash
git clone https://github.com/beydah/skill-sync.git
cd skill-sync
pip install -e ".[dev]"
pytest -v
```

## Engineering Rules

1. **Zero runtime dependencies:** Keep `src/skill_sync/` and `skills/skill-sync/tools/` strictly Python 3.10+ stdlib.
2. **Strict 5-file symmetry:** Maintain 5 core modules in `src/skill_sync/` (`adapters`, `cli`, `config`, `engine`, `security`), 5 uppercase guides in `docs/` + `docs/assets/`, 5 main test suites in `tests/`, and the 5×5 built-in skill kit in `skills/skill-sync/`.
3. **Pure planning & idempotency:** `build_plan()` must never touch disk; shared destinations across harnesses must coalesce into one action; a second `sync` run must report 0 pending changes.
4. **CWE-312 zero-leak security:** Never echo raw secret values or credential literals into error messages, JSON payloads, or logs.
5. **Isolated tests:** Never touch real `$HOME` in tests; always use `tmp_path` / `fake_home`.
6. **Preserve user state:** Never clobber unrelated JSON keys, TOML tables, Markdown notes, or `LOCAL.md` files.

## Reference GitHub Actions CI Matrix

Enable CI by placing the workflow below at `.github/workflows/ci.yml`:

```yaml
name: CI
on: [push, pull_request]
jobs:
  test:
    strategy:
      matrix:
        os: [ubuntu-latest, macos-latest, windows-latest]
        python-version: ["3.10", "3.11", "3.12", "3.13"]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
      - run: python -m pip install -e ".[dev]"
      - run: pytest -v tests skills/skill-sync/tests
      - run: skill-sync --version
```
