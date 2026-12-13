"""Module entrypoint for `python -m skill_sync`."""

from __future__ import annotations

import sys

from skill_sync.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
