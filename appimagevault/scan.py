"""Build the AppImage catalog from GitHub. Read-only: it only searches and queries public repos.

Candidates come from GitHub repository search plus the public AppImageHub feed. A repo is kept
only if one of its recent releases really ships an .AppImage file.
"""
import calendar
import html
import http.client
import io
import json
import math
import os
import re
import shutil
import subprocess
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request

from . import community, polish, system

KOMI = "komi-store/komi-store-backend-data"
AM, AM_LIMIT = "ivan-hc/AM", 60_000_000
FEED = "https://appimage.github.io/feed.json"
API = "https://api.github.com"
BASES = ["topic:appimage", "topic:appimages", "topic:linux-app appimage",
         "appimage in:name,description"]
SLICES = ["stars:>=5000", "stars:1000..4999", "stars:300..999", "stars:100..299",
          "stars:40..99", "stars:15..39", "stars:5..14", "stars:3..4", "stars:2", "stars:1"]
README = ["appimage in:readme stars:>=20000", "appimage in:readme stars:7000..19999",
          "appimage in:readme stars:3000..6999", "appimage in:readme stars:1500..2999",
          "appimage in:readme stars:800..1499", "appimage in:readme stars:500..799"]
# Projects from the last 90 days that are rising quickly. Many ship an AppImage without saying so up front.
RISING = (["stars:>=2000", "stars:1000..1999", "stars:700..999", "stars:500..699"]
          + [f"linux stars:{r}" for r in ("100..499", "40..99", "28..39", "20..27")]
          + [f"appimage in:readme stars:{r}" for r in ("100..499", "40..99", "20..39", "14..19", "10..13", "7..9", "6", "5")])
REPO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+$")


def token():
    from_env = os.environ.get("APPIMAGEVAULT_TOKEN")  # used by the scheduled list build
    if from_env:
        return from_env
    if not shutil.which("gh"):
        raise RuntimeError("Refreshing the catalog needs the GitHub CLI (gh).")
    r = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, env=system.clean_env())
    if r.returncode or not r.stdout.strip():
        raise RuntimeError("Not logged in to GitHub. Run: gh auth login")
    return r.stdout.strip()


def _request(url, tok, body=None, tries=4):
    for attempt in range(tries):
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "appimagevault"}
        if tok and url.startswith(API + "/"):
            headers["Authorization"] = "Bearer " + tok
        req = urllib.request.Request(url, data=body, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            limited = e.code == 429 or (e.code == 403 and (
                e.headers.get("x-ratelimit-remaining") == "0" or e.headers.get("retry-after")))
            if limited:
                reset = int(e.headers.get("x-ratelimit-reset") or 0) - time.time()
                time.sleep(min(max(int(e.headers.get("retry-after") or 0), reset, 5) + 1,
                               int(os.environ.get("APPIMAGEVAULT_MAX_WAIT") or 90)))
            elif e.code >= 500 and attempt < tries - 1:
                time.sleep(2 * (attempt + 1))
            else:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException, ValueError):
            # includes replies cut off partway through (IncompleteRead, half-finished JSON)
            if attempt == tries - 1:
                raise
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("GitHub kept rate limiting the scan; try again later")


def search(tok, say):
    found = {}
    queries = [f"{b} {s}" for b in BASES for s in SLICES] + README
    since = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 90 * 86400))
    queries += [f"{q} created:>={since}" for q in RISING]
    for n, q in enumerate(queries, 1):
        for page in range(1, 11):
            url = f"{API}/search/repositories?per_page=100&page={page}&sort=updated&q=" + urllib.parse.quote(q)
            data = _request(url, tok)
            for it in data["items"]:
                if not it["archived"] and not it["fork"]:
                    found[it["full_name"].lower()] = it["full_name"]
            time.sleep(2.1)  # search allows 30 requests a minute
            if len(data["items"]) < 100:
                break
        say(f"Searching GitHub {n}/{len(queries)}: {len(found)} candidates")
    return found


class LimitReached(RuntimeError):
    pass


def optional_token():
    try:
        return token()
    except (RuntimeError, OSError):
        return None


def latest_release(app, tok=None, opener=urllib.request.urlopen):
    """The release fields of one listed app, read from GitHub's public API. Works without a login.

    Returns None if no recent release has a suitable AppImage. Unlike _request, this does not wait
    when GitHub's hourly limit is reached, because someone is watching.
    """
    if not REPO_RE.match(app["id"]):
        raise ValueError("bad project name")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "appimagevault"}
    if tok:
        headers["Authorization"] = "Bearer " + tok
    req = urllib.request.Request(f"{API}/repos/{app['id']}/releases?per_page=10", headers=headers)
    try:
        with opener(req, timeout=30) as r:
            releases = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 401 and tok:  # an expired login must not stop a public read
            return latest_release(app, None, opener)
        if e.code == 429 or (e.code == 403 and (
                e.headers.get("x-ratelimit-remaining") == "0" or e.headers.get("retry-after"))):
            raise LimitReached("GitHub's request limit was reached") from e
        raise
    hits = [(x, pick_asset(x["assets"])) for x in releases if not x["draft"] and x["published_at"]]
    hits = [(x, a) for x, a in hits if a]
    if not hits:
        return None
    release, asset = ([h for h in hits if not h[0]["prerelease"]] or hits)[0]
    digest = asset.get("digest") or ""
    published = calendar.timegm(time.strptime(release["published_at"], "%Y-%m-%dT%H:%M:%SZ"))
    return {"version": release["tag_name"], "released": published, "prerelease": release["prerelease"],
            "release_url": release["html_url"], "asset": asset["name"], "size": asset["size"],
            "url": asset["browser_download_url"], "sha256": digest[7:] if digest.startswith("sha256:") else None}


def plain_text(value):
    text = html.unescape(re.sub(r"<[^>]*>", " ", value if isinstance(value, str) else ""))
    return " ".join(text.split())[:400]


def feed():
    out = {}
    for it in _request(FEED, None)["items"]:
        for link in it.get("links") or []:
            if link.get("type") == "GitHub" and REPO_RE.match(link.get("url") or ""):
                icons = [i for i in (it.get("icons") or []) if i]
                out[link["url"].lower()] = {
                    "repo": link["url"], "categories": [c for c in (it.get("categories") or []) if c],
                    "icon": "https://appimage.github.io/database/" + icons[0] if icons else None,
                    "desc": plain_text(it.get("description")),
                    "screenshots": ["https://appimage.github.io/database/" + urllib.parse.quote(x)
                                    for x in (it.get("screenshots") or [])[:3] if isinstance(x, str) and "://" not in x],
                    "glibc": it["glibc_required"] if re.fullmatch(r"\d+\.\d+(\.\d+)?", str(it.get("glibc_required"))) else None}
    return out


FIELDS = """nameWithOwner description stargazerCount isArchived isFork pushedAt homepageUrl
 licenseInfo{spdxId} primaryLanguage{name} owner{avatarUrl(size:128)}
 repositoryTopics(first:20){nodes{topic{name}}}
 releases(first:6,orderBy:{field:CREATED_AT,direction:DESC}){nodes{tagName publishedAt isPrerelease isDraft url
   releaseAssets(first:60){nodes{name size downloadCount downloadUrl digest}}}}"""


def graphql(tok, repos, fields=FIELDS):
    """Return (complete repos, names whose data came back incomplete).

    GitHub answers oversized queries with partial data plus errors, leaving blanks behind,
    so a repository with any such error is never used as it is.
    """
    parts = []
    for i, full in enumerate(repos):
        owner, name = full.split("/", 1)
        parts.append(f"r{i}:repository(owner:{json.dumps(owner)},name:{json.dumps(name)}){{{fields}}}")
    res = _request(API + "/graphql", tok, json.dumps({"query": "query{" + " ".join(parts) + "}"}).encode())
    data = res.get("data")
    if not data:
        raise RuntimeError(str(res.get("errors"))[:300])
    bad = set()
    for e in res.get("errors") or []:
        if e.get("type") == "NOT_FOUND":  # renamed or deleted repository
            continue
        path = e.get("path") or []
        if not path or path[0] not in data:
            raise RuntimeError(e.get("message", "GitHub query failed")[:300])
        bad.add(path[0])
    # "requested" remembers the name asked for: a renamed project answers under its new name
    good = [dict(v, requested=repos[int(k[1:])]) for k, v in data.items() if v and k not in bad]
    return good, [repos[int(k[1:])] for k in sorted(bad, key=lambda k: int(k[1:]))]


# Used for repositories whose releases are too large for the normal query
LIGHT = FIELDS.replace("releases(first:6,", "releases(first:3,").replace("releaseAssets(first:60)",
                                                                        "releaseAssets(first:40)")
BATCH = 8


def details(tok, repos, say=lambda m: None, cache=None):
    cache = {} if cache is None else cache
    pending = [r for r in repos if r not in cache]
    out, failed = [cache[r] for r in repos if cache.get(r)], []
    todo = [(pending[i:i + BATCH], FIELDS) for i in range(0, len(pending), BATCH)]
    done = len(repos) - len(pending)
    while todo:
        batch, fields = todo.pop(0)
        try:
            good, incomplete = graphql(tok, batch, fields)
            error = "GitHub resource limit"
        except Exception as e:  # large batches can time out
            good, incomplete, error = [], batch, str(e)[:120]
        out += good
        by_name = {g.get("requested", g["nameWithOwner"]).lower(): g for g in good}
        for r in batch:
            if r not in incomplete:
                cache[r] = by_name.get(r.lower())
                done += 1
        if len(incomplete) > 1:  # retry only what was incomplete, in smaller pieces
            half = len(incomplete) // 2
            todo[:0] = [(incomplete[:half], fields), (incomplete[half:], fields)]
        elif incomplete and fields != LIGHT:
            todo.insert(0, (incomplete, LIGHT))
        elif incomplete:
            failed.append((incomplete[0], error))
            done += 1
        say(f"Checking releases {done}/{len(repos)}: {len(out)} read, {len(failed)} failed")
    return out, failed


OTHER_ARCH = re.compile(r"aarch64|arm64|armv7|armhf|(?<![a-z])arm(?![a-z])|i386|i686|riscv|loongarch|ppc64", re.I)


def pick_asset(assets):
    """The x86_64 AppImage in a release, preferring an explicit x86_64/amd64 name."""
    c = [a for a in assets if a["name"].lower().endswith(".appimage") and not OTHER_ARCH.search(a["name"])]
    c.sort(key=lambda a: (not re.search(r"x86[_-]64|amd64|x64", a["name"], re.I),
                          bool(re.search(r"debug|nightly|cli|server|legacy", a["name"], re.I)), len(a["name"])))
    return c[0] if c else None


# Word patterns per category. A match in the project's tags counts most, then its name, then its description.
RULES = {
    "Games": r"\b(games?|gaming|emulat\w*|minecraft|steam|proton|wine-?ge|retro-?arch|roguelike|rpg|chess|puzzle|speedrun\w*|mods?|modding|recomp\w*|nintendo|playstation)\b",
    "AI": r"\b(ai|llms?|chatgpt|ollama|claude|machine.learning|stable.diffusion|agentic|ai.agents?|mcp|genai)\b",
    "Media": r"\b(speech.to.text|dictation|transcri\w+|music|audio|videos?|podcasts?|spotify|youtube|iptv|streaming|midi|daw|anime|media|movies?|subtitles?|recorder|radio|sdr)\b",
    "Graphics": r"\b(cnc|g-?code|3d.print\w*|images?|photos?|paint\w*|draw\w*|3d|cad|screenshots?|wallpapers?|pixel.art|svg|fonts?|slicer|slicing|rendering|animation|graphics)\b",
    "Developer": r"\b(ide|code.editor|text.editor|vim|neovim|redis|elasticsearch|modbus|plc|serial.port|reverse.engineering|hex.editor|appimage.?builder|packaging|linuxdeploy|devops|kubectl|developers?|developer.tools|devtools|git|databases?|sql\w*|api.client|terminal|debug\w*|docker|kubernetes|ssh|sdk|compiler|programming|coding)\b",
    "Internet": r"\b(browser|chat|e-?mail|download\w*|remote.desktop|file.transfer|v2ray|clash|frp|bittorrent|p2p|torrent|matrix|discord|telegram|whatsapp|messag\w*|rss|vpn|network\w*|proxy|file.sharing)\b",
    "Office": r"\b(notes?|note.taking|pomodoro|time.track\w*|kanban|reminders?|epub|markdown|office|documents?|pdf|to-?do|tasks?|calendar|finance|budget\w*|invoic\w*|billing|e-?books?|writing|knowledge.base|spreadsheet\w*)\b",
    "Security": r"\b(passwords?|password.manager|encrypt\w*|cybersecurity|2fa|totp|authenticator|wallet|vault|firewall|pentest\w*)\b",
    "System": r"\b(system.monitor|system.utility|gpu|rgb|wine|window.manager|backup\w*|disk\w*|file.manager|usb|drivers?|clipboard|keyboard|hardware|cleaner|package.manager|partition\w*|launcher)\b",
    "Education": r"\b(education\w*|learn\w*|students?|flashcards?|astronomy|chemistry|physics|math\w*|scien\w*)\b",
}
# Chinese words for the same ideas (word boundaries do not work inside Chinese text)
CJK = {"Games": "游戏", "Media": "音乐|视频|播放器|语音", "Internet": "下载|代理|浏览器|聊天", "Office": "笔记|文档|办公",
       "Developer": "开发|编程|终端", "Graphics": "图片|图像|截图", "System": "系统监控|备份|清理"}
PRIORITY = ["Games", "Security", "Media", "Graphics", "Office", "Internet", "System", "Education", "Developer", "AI"]
FEED_CATS = {"Game": "Games", "Audio": "Media", "Video": "Media", "AudioVideo": "Media", "Graphics": "Graphics",
             "Development": "Developer", "Network": "Internet", "Office": "Office", "System": "System",
             "Education": "Education", "Science": "Education", "Security": "Security"}
STALE_DAYS = 730


def categorize(name, desc, topics=(), feed_cats=()):
    scores = dict.fromkeys(PRIORITY, 0.0)
    texts = [(" ".join(topics), 3.0, 9.0), (name, 2.0, 4.0), (desc, 1.0, 4.0)]  # text, weight, cap
    for cat, pattern in RULES.items():
        for text, weight, cap in texts:
            hits = {m.group(0).lower() for m in re.finditer(pattern, text.replace("_", " "), re.I)}
            scores[cat] += min(len(hits) * weight, cap)
        if cat in CJK:
            scores[cat] += min(len(set(re.findall(CJK[cat], f"{name} {desc}"))), 4)
    for c in feed_cats:
        if c in FEED_CATS:
            scores[FEED_CATS[c]] += 3.0
    best = max(PRIORITY, key=lambda c: scores[c])  # ties go to the earlier category
    return best if scores[best] > 0 else "Utilities"


def build(raw, feed_map, now):
    apps, seen, blocked = [], set(), community.blocked()
    for r in raw:
        if r["nameWithOwner"].lower() in blocked:
            continue
        if r["isArchived"] or r["nameWithOwner"].lower() in seen:  # old and new names reach one project
            continue
        seen.add(r["nameWithOwner"].lower())
        rels = [x for x in r["releases"]["nodes"] if not x["isDraft"] and x["publishedAt"]]
        hits = [(x, pick_asset(x["releaseAssets"]["nodes"])) for x in rels]
        hits = [(x, a) for x, a in hits if a]
        if not hits:
            continue
        stable = [h for h in hits if not h[0]["isPrerelease"]]
        rel, asset = (stable or hits)[0]
        full = r["nameWithOwner"]
        owner, name = full.split("/", 1)
        topics = [t["topic"]["name"] for t in r["repositoryTopics"]["nodes"]]
        info = feed_map.get(full.lower(), {})
        desc = (r["description"] or "").strip() or info.get("desc", "")  # AppImageHub often has one
        downloads = sum(a["downloadCount"] for x in rels for a in x["releaseAssets"]["nodes"]
                        if a["name"].lower().endswith(".appimage"))
        published = time.mktime(time.strptime(rel["publishedAt"], "%Y-%m-%dT%H:%M:%SZ")) - time.timezone
        age = max((now - published) / 86400, 0)
        stars = r["stargazerCount"]
        score = (2.0 * math.log10(stars + 1) + math.log10(downloads + 1)) * (0.45 + 0.55 * math.exp(-age / 240))
        if polish.is_community_build(full):
            score *= 0.6  # rank the developer's own release first
        if age > STALE_DAYS:
            score *= 0.6  # older releases may still work, but rank them lower
        digest = asset.get("digest") or ""
        apps.append({
            "id": full, "name": re.sub(r"[-_]releases?$", "", name, flags=re.I) or name, "owner": owner, "desc": desc[:400],
            "stars": stars, "downloads": downloads, "score": round(score, 3),
            "category": categorize(name, desc, topics, info.get("categories", [])),
            "topics": topics[:10], "license": (r["licenseInfo"] or {}).get("spdxId"),
            "language": (r["primaryLanguage"] or {}).get("name"), "homepage": r["homepageUrl"] or None,
            "icon": r["owner"]["avatarUrl"], "app_icon": info.get("icon"),
            "version": rel["tagName"], "released": int(published), "prerelease": rel["isPrerelease"],
            "release_url": rel["url"], "asset": asset["name"], "size": asset["size"],
            "url": asset["downloadUrl"],
            "sha256": digest[7:] if digest.startswith("sha256:") else None,
            "listed": full.lower() in feed_map,
            "screenshots": info.get("screenshots", []), "glibc": info.get("glibc"),
        })
    apps.sort(key=lambda a: -a["score"])
    return apps


def komi(say=lambda m: None):
    """Project names from Komi Store's published lists (komi-store-backend-data, Apache-2.0).

    Only the public files in that repository are read, not Komi Store's online service. The lists
    cover several platforms and file types; our own release check decides what has an AppImage.
    """
    try:
        tree = _request(API + f"/repos/{KOMI}/git/trees/main?recursive=1", None)["tree"]
    except Exception as e:
        say(f"Komi Store lists could not be read, continuing without them: {str(e)[:100]}")
        return {}
    found = {}
    for path in [t["path"] for t in tree if re.fullmatch(r"cached-data/[\w/-]+\.json", t["path"])]:
        try:
            listing = _request(f"https://raw.githubusercontent.com/{KOMI}/main/{path}", None)
            for it in listing["repositories"]:
                name = it.get("fullName")
                if isinstance(name, str) and REPO_RE.match(name):
                    found.setdefault(name.lower(), name)
        except Exception as e:
            say(f"Skipped a Komi Store list ({path}): {str(e)[:100]}")
    return found


def am_catalog(say=lambda m: None):
    """Project names from the AM / Portable Linux Apps catalog (ivan-hc/AM on GitHub, GPL-3.0).

    The repository is downloaded once and its install scripts are read as text. Nothing is unpacked
    to disk or run, and only the GitHub project names are used.
    """
    try:
        req = urllib.request.Request(f"https://codeload.github.com/{AM}/tar.gz/refs/heads/main",
                                     headers={"User-Agent": "appimagevault"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read(AM_LIMIT + 1)
        if len(data) > AM_LIMIT:
            raise ValueError("the download is unexpectedly large")
        return am_names(data)
    except Exception as e:
        say(f"The AM catalog could not be read, continuing without it: {str(e)[:100]}")
        return {}


def am_names(data):
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member in archive:
            path = member.name.partition("/")[2]
            if member.isfile() and path.startswith("programs/x86_64") and member.size < 5_000_000:
                files[path] = archive.extractfile(member).read().decode("utf-8", "replace")
    found = {}
    for line in files.get("programs/x86_64-appimages", "").splitlines():
        if not line.startswith("\u25c6 ") or len(line.split()) < 2:
            continue
        site = re.search(r"""^\s*SITE=["']?([^"'\n]+)""", files.get("programs/x86_64/" + line.split()[1], ""), re.M)
        if site:
            value = site.group(1).strip()
            names = [value] if REPO_RE.match(value) else re.findall(r"github\.com/([A-Za-z0-9][\w-]*/[\w.-]+)", value)
            for name in names:
                name = re.sub(r"\.git$", "", name.rstrip("."))
                if REPO_RE.match(name):
                    found.setdefault(name.lower(), name)
    return found


def listed_before():
    """Projects in the list that ships with the app, so a refresh checks every one of them again."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "catalog.json"), encoding="utf-8") as f:
            return {a["id"].lower(): a["id"] for a in json.load(f)["apps"]}
    except (OSError, ValueError, KeyError):
        return {}


# Projects to check on every scan because searching does not find them (their details never say "AppImage")
EXTRA = ["komi-store/komi-store", "XiaoYouChR/Ghost-Downloader-3", "Vencord/Vesktop", "RPCS3/rpcs3-binaries-linux"]


def run(say=print, cache=None):
    tok = token()
    say("Reading the AppImageHub list")
    feed_map = feed()
    found = search(tok, say)
    for k, v in feed_map.items():
        found.setdefault(k, v["repo"])
    say("Reading Komi Store's published lists")
    for k, name in komi(say).items():
        found.setdefault(k, name)
    say("Reading the AM catalog")
    for k, name in am_catalog(say).items():
        found.setdefault(k, name)
    for k, name in listed_before().items():
        found.setdefault(k, name)
    for name in EXTRA + [e["repo"] for e in community.load().values()]:
        found.setdefault(name.lower(), name)
    repos = sorted(found.values(), key=str.lower)
    raw, failed = details(tok, repos, say, cache)
    now = time.time()
    apps = build(raw, feed_map, now)
    return {"generated": int(now), "checked": len(repos), "unreadable": len(failed), "apps": apps}, failed
