#!/usr/bin/env python3
"""Rebuild the bundled catalog. Progress is saved, so a stopped scan resumes where it left off.

Usage: python3 run_scan.py PROGRESS_FILE
"""
import os
import sys
import time

from appimagevault import library, scan

cache_path = os.path.abspath(sys.argv[1])
cache = library._read(cache_path, {})
last = [0.0]


def say(message):
    if time.time() - last[0] > 20:
        last[0] = time.time()
        library.write_json(cache_path, cache)
        print(message, flush=True)


try:
    catalog, failed = scan.run(say, cache)
finally:
    library.write_json(cache_path, cache)
library.write_json(os.path.join(os.path.dirname(os.path.abspath(__file__)), "appimagevault", "data", "catalog.json"), catalog)
print("DONE checked", catalog["checked"], "apps", len(catalog["apps"]), "unreadable", len(failed))
print(failed[:10])
