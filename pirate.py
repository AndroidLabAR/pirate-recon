#!/usr/bin/env python3
"""Launcher so the guide's `python3 pirate.py <command>` keeps working."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pirate_recon.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
