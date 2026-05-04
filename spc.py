"""
Statistical Process Controller — launcher.

Run from this directory:
  python spc.py capture-reference --output reference.json
  python spc.py check --reference reference.json

Or: python -m rew_spc check --reference reference.json
"""

from __future__ import annotations

import sys

from rew_spc.cli import main

if __name__ == "__main__":
    sys.exit(main())
