import hashlib
import os
import sys
import time
import urllib.request

from appimagevault import scan

repo = "AppImage/appimagetool"
good, _ = scan.details(scan.token(), [repo])
tool = scan.build(good, {}, time.time())[0]
with urllib.request.urlopen(tool["url"], timeout=120) as r:
    data = r.read()
if not tool["sha256"] or hashlib.sha256(data).hexdigest() != tool["sha256"]:
    sys.exit("appimagetool failed its download check")
path = os.path.join(sys.argv[1], "appimagetool.AppImage")
with open(path, "wb") as f:
    f.write(data)
os.chmod(path, 0o755)
