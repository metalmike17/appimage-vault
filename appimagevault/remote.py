"""Download the published app list. It comes over the network, so every entry is checked."""
import gzip
import io
import json
import time
import urllib.parse
import urllib.request

from . import library, scan

LIMIT = 40_000_000
TEXT = ("id", "name", "owner", "desc", "category", "version", "release_url", "asset", "url")
NUMBERS = ("stars", "downloads", "score", "size", "released")
IMAGE_HOSTS = ("avatars.githubusercontent.com", "appimage.github.io")


def _optional_text(value):
    return value if isinstance(value, str) and len(value) < 600 else None


def _image(value):
    value = _optional_text(value)
    u = urllib.parse.urlparse(value or "")
    return value if u.scheme == "https" and u.netloc in IMAGE_HOSTS else None


def clean_app(a):
    """A safe copy of one entry, or None if it cannot be trusted to be well formed."""
    try:
        if not all(isinstance(a[k], str) and len(a[k]) < 2000 for k in TEXT):
            return None
        if not all(type(a[k]) in (int, float) and 0 <= a[k] < 1e13 for k in NUMBERS):
            return None
        if not scan.REPO_RE.match(a["id"]) or a["id"].split("/")[0] != a["owner"]:
            return None
        library.check_url(a)
        library.safe_filename(a["asset"])
        if not a["release_url"].lower().startswith(f"https://github.com/{a['id']}/releases/".lower()):
            return None
        sha = a.get("sha256")
        if sha is not None and not (isinstance(sha, str) and len(sha) == 64 and all(c in "0123456789abcdefABCDEF" for c in sha)):
            return None
        out = {k: a[k] for k in TEXT + NUMBERS}
        out["name"] = out["name"].strip() or a["id"].split("/")[1]
        glibc = _optional_text(a.get("glibc"))
        shots = a.get("screenshots") if isinstance(a.get("screenshots"), list) else []
        topics = a.get("topics") if isinstance(a.get("topics"), list) else []
        out.update(sha256=sha, icon=_image(a.get("icon")), app_icon=_image(a.get("app_icon")),
                   screenshots=[x for x in map(_image, shots[:3]) if x],
                   topics=[t for t in map(_optional_text, topics[:10]) if t],
                   glibc=glibc if glibc and glibc.replace(".", "").isdigit() else None,
                   license=_optional_text(a.get("license")), language=_optional_text(a.get("language")),
                   homepage=_optional_text(a.get("homepage")), prerelease=a.get("prerelease") is True,
                   listed=a.get("listed") is True)
        return out
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def parse(data, minimum=500):
    cat = json.loads(data)
    generated = cat["generated"]
    if type(generated) is not int or not 0 < generated < time.time() + 86400:
        raise ValueError("the published list has a bad date")
    apps, seen = [], set()
    for raw in cat["apps"]:
        a = clean_app(raw) if isinstance(raw, dict) else None
        if a and a["id"].lower() not in seen:
            seen.add(a["id"].lower())
            apps.append(a)
    if len(apps) < minimum:
        raise ValueError("the published list looks incomplete, so it was not used")
    return {"generated": generated, "checked": int(cat.get("checked", 0)), "apps": apps}


def fetch(url, minimum=500, opener=urllib.request.urlopen):
    if urllib.parse.urlparse(url).scheme != "https":
        raise ValueError("the app list address must use https")
    with opener(urllib.request.Request(url, headers={"User-Agent": "appimagevault"}), timeout=60) as r:
        data = r.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("the published list is unexpectedly large")
    if data[:2] == b"\x1f\x8b":  # gzip; stop unpacking at the same limit
        with gzip.open(io.BytesIO(data)) as f:
            data = f.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("the published list is unexpectedly large")
    return parse(data, minimum)
