#!/usr/bin/env python3
"""Rebuild everything the website loads, then check it.

    python3 scripts/build.py

Runs, in order: build_gtfs.py (transcriptions -> GTFS), build_site_data.py (GTFS -> JSON),
make_report.py (data/REPORT.md) and validate.py. Stop positions are NOT recomputed here:
that needs the OpenStreetMap exports (see scripts/place_stops.py).
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for script in ('build_gtfs.py', 'build_site_data.py', 'make_report.py', 'validate.py'):
    print('== ' + script)
    code = subprocess.call([sys.executable, os.path.join(HERE, script)] + (sys.argv[1:] if script == 'validate.py' else []))
    if code:
        sys.exit(code)
