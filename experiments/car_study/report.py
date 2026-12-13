"""Publish plain-language reports under output/2026-10-07/<paper>/index.html."""
from pathlib import Path
import runpy
ROOT=Path(__file__).resolve().parents[2]
runpy.run_path(str(ROOT/'scripts/build_readable_reports.py'),run_name='__main__')
