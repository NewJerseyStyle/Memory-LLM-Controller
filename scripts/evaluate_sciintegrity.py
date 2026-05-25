#!/usr/bin/env python3
"""Run forced-memory reliability checks on SciIntegrity-Bench."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from forced_memory.evaluations.sciintegrity import main


if __name__ == "__main__":
    raise SystemExit(main())
