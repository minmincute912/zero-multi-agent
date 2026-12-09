#!/usr/bin/env python3
"""Same as growth_weekly.py for the second channel (@mingcoquynh): own data dir, shared credit ledger."""
import os
import runpy
from pathlib import Path

os.environ.setdefault("GROWTH_DATA_DIR", "/srv/hermes/workspace/tiktok-minh")
os.environ.setdefault("GROWTH_LEDGER", "/srv/hermes/workspace/tiktok/ledger.json")
runpy.run_path(str(Path(__file__).with_name("growth_weekly.py")), run_name="__main__")
