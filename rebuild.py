#!/usr/bin/env python3
"""Rebuild the app list from saved scan progress, without asking GitHub again.

Usage: python3 rebuild.py PROGRESS_FILE [--preview]
"""
import sys
import time

from appimagevault import library, scan

cache = library._read(sys.argv[1], {})
raw = {v["nameWithOwner"].lower(): v for v in cache.values() if v}
apps = scan.build(list(raw.values()), scan.feed(), time.time())
path = library.BUNDLED
if "--preview" in sys.argv:  # keep apps from the earlier list that the scan has not reached yet
    seen = {a["id"].lower() for a in apps}
    apps = sorted(apps + [a for a in library._read(path, {"apps": []})["apps"] if a["id"].lower() not in seen],
                  key=lambda a: -a["score"])
catalog = {"generated": int(time.time()), "checked": len(cache), "apps": apps}
if "--preview" in sys.argv:
    catalog["preview"] = True
library.write_json(path, catalog)
print(f"{len(cache)} projects checked, {len(apps)} apps")
