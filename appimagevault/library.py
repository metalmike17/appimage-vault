"""Install, update, launch and remove AppImages. Installing never runs the downloaded file."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.parse
import urllib.request

from . import diagnose, polish, system

LAUNCH_WAIT = 5  # seconds to watch for an app that fails right away
HOME = os.path.expanduser("~")
APPS_DIR = os.environ.get("APPIMAGEVAULT_APPS") or os.path.join(HOME, "App Images")
DATA_HOME = os.environ.get("XDG_DATA_HOME") or os.path.join(HOME, ".local", "share")
STATE_DIR = os.path.join(DATA_HOME, "appimagevault-data")
MENU_DIR = os.path.join(DATA_HOME, "applications")
ICON_DIR = os.path.join(STATE_DIR, "icons")
BUNDLED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "catalog.json")


def downloads_dir():
    """The desktop's own Downloads folder, or ~/Downloads when none is set."""
    config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config")
    try:
        with open(os.path.join(config, "user-dirs.dirs"), encoding="utf-8") as f:
            found = re.findall(r'^\s*XDG_DOWNLOAD_DIR="(.*)"\s*$', f.read(), re.M)
    except (OSError, ValueError):
        found = []
    path = re.sub(r"^\$HOME(?=/|$)", lambda m: HOME, found[-1]) if found else ""
    if os.path.isabs(path) and os.path.normpath(path) != os.path.normpath(HOME):  # the home folder means "not set"
        return path
    return os.path.join(HOME, "Downloads")


def _identity(path):
    """Enough to tell whether a file is still the one that was downloaded."""
    s = os.lstat(path)
    return s.st_mode, s.st_ino, s.st_size, s.st_mtime_ns


def _read(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(value, f, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def load_catalog():
    empty = {"generated": 0, "checked": 0, "apps": []}
    a = _read(BUNDLED, empty)
    b = _read(os.path.join(STATE_DIR, "catalog.json"), empty)
    return b if b["generated"] >= a["generated"] else a  # the same list may hold newer update-check results


def save_catalog(cat):
    write_json(os.path.join(STATE_DIR, "catalog.json"), cat)


# Choices made on the Settings page. All are on/off and off to begin with.
SETTINGS = ("download_check_only", "hide_community", "hide_previews", "hide_old")


def load_settings():
    saved = _read(os.path.join(STATE_DIR, "settings.json"), {})
    saved = saved if isinstance(saved, dict) else {}
    return {key: saved.get(key) is True for key in SETTINGS}


def save_setting(key, value):
    if key not in SETTINGS or not isinstance(value, bool):
        raise ValueError("unknown setting")
    settings = load_settings()
    settings[key] = value
    write_json(os.path.join(STATE_DIR, "settings.json"), settings)
    return settings


def slug(app_id):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", app_id.replace("/", "__"))


def safe_filename(name):
    base = re.sub(r"[^A-Za-z0-9._+-]+", "-", os.path.basename(name)).lstrip(".-")
    if not base.lower().endswith(".appimage"):
        raise ValueError("not an AppImage file name")
    return base


def check_url(app):
    """Only accept release downloads that belong to the app's own GitHub repository."""
    u = urllib.parse.urlparse(app["url"])
    prefix = f"/{app['id']}/releases/download/".lower()
    path = urllib.parse.unquote(u.path)
    if u.scheme != "https" or u.netloc != "github.com" or not path.lower().startswith(prefix) or "/../" in path:
        raise ValueError("download address does not match the project's GitHub releases")


def stem(filename):
    """App name part of a file name, without version and architecture, to spot existing copies."""
    s = re.sub(r"\.appimage$", "", filename.lower())
    s = re.split(r"[-_ ]v?\d|[-_.](?:x86[_-]64|amd64|x64|linux)", s)[0]
    return re.sub(r"[^a-z0-9]", "", s)


def migrate_old_data(old_name="linux" + "loot-data"):
    """Bring install records over from the app's earlier name, so earlier installs stay managed."""
    old = os.path.join(DATA_HOME, old_name)
    if not os.path.isdir(old) or os.path.exists(STATE_DIR):
        return False
    os.rename(old, STATE_DIR)
    for rec in _read(os.path.join(STATE_DIR, "installed.json"), {}).values():
        menu = rec.get("menu")
        if menu and os.path.isfile(menu):  # its icon lived in the old folder
            with open(menu, encoding="utf-8") as f:
                text = f.read()
            with open(menu, "w", encoding="utf-8") as f:
                f.write(text.replace(old + os.sep, STATE_DIR + os.sep)
                        .replace("X-Linux" + "Loot-ID=", "X-AppImageVault-ID="))
    return True


class Library:
    def __init__(self):
        self.lock = threading.Lock()
        self.jobs = {}
        self.downloads = {}  # "Download only" files. Kept in memory: they are not managed.
        self.path = os.path.join(STATE_DIR, "installed.json")

    def records(self):
        return _read(self.path, {})

    def installed(self):
        return {k: dict(v, missing=not os.path.isfile(v["path"])) for k, v in self.records().items()}

    def unmanaged(self):
        """AppImages in the folder that AppImage Vault did not install. It can launch but never removes them."""
        mine = {v["path"] for v in self.records().values()}
        try:
            names = sorted(os.listdir(APPS_DIR), key=str.lower)
        except OSError:
            return []
        return [{"file": n, "size": os.path.getsize(os.path.join(APPS_DIR, n)), "stem": stem(n),
                 "modified": int(os.path.getmtime(os.path.join(APPS_DIR, n)))}
                for n in names if n.lower().endswith(".appimage")
                and os.path.isfile(os.path.join(APPS_DIR, n)) and os.path.join(APPS_DIR, n) not in mine]

    # downloads
    def start(self, app, kind="install"):
        with self.lock:
            if self.jobs.get(app["id"], {}).get("state") == "running":
                return {"ok": False, "message": "Already downloading"}
            job = {"state": "running", "kind": kind, "done": 0, "total": app["size"], "message": "", "cancel": False}
            self.jobs[app["id"]] = job
        threading.Thread(target=self._run, args=(app, job), daemon=True).start()
        return {"ok": True, "message": f"Downloading {app['name']}"}

    def cancel(self, app_id):
        if app_id in self.jobs:
            self.jobs[app_id]["cancel"] = True
        return {"ok": True, "message": "Cancelling"}

    def _run(self, app, job):
        try:
            if job["kind"] == "download":
                path = self.download(app, job)
                done = f"{app['name']} saved to your Downloads folder as {os.path.basename(path)}"
                verified = bool(app.get("sha256"))
            else:
                verified = self.install(app, job)
                done = f"{app['name']} installed"
            job.update(state="done", message=done + (
                ", download check passed" if verified else " (no download check was available)"))
        except Exception as e:  # shown in the page
            job.update(state="error", message=str(e))

    def install(self, app, job, opener=urllib.request.urlopen):
        check_url(app)
        filename = safe_filename(app["asset"])
        os.makedirs(APPS_DIR, exist_ok=True)
        old = self.records().get(app["id"])
        taken = {v["path"] for k, v in self.records().items() if k != app["id"]}
        dest = os.path.join(APPS_DIR, filename)
        if (os.path.lexists(dest) and (not old or old["path"] != dest)) or dest in taken:
            dest = os.path.join(APPS_DIR, f"{slug(app['owner'])}-{filename}")
            if os.path.lexists(dest) and (not old or old["path"] != dest):
                raise RuntimeError(f"{filename} already exists in App Images; nothing was overwritten")
        if shutil.disk_usage(APPS_DIR).free < app["size"] + 200_000_000:
            raise RuntimeError("Not enough free disk space")
        part = os.path.join(APPS_DIR, f".{slug(app['id'])}.part")
        try:
            self._fetch(app, job, part, opener)
            os.replace(part, dest)
        finally:
            if os.path.exists(part):
                os.remove(part)
        if old and old["path"] != dest:
            self._trash(old["path"])
        rec = {"id": app["id"], "name": app["name"], "version": app["version"], "path": dest,
               "installed": int(time.time()), "verified": bool(app.get("sha256"))}
        rec["menu"] = self._menu_entry(app, dest)
        stale = old and old.get("menu")
        if stale and stale != rec["menu"] and os.path.isfile(stale):  # an entry under an earlier name
            os.remove(stale)
        with self.lock:
            all_ = self.records()
            all_[app["id"]] = rec
            write_json(self.path, all_)
        return rec["verified"]

    def _fetch(self, app, job, part, opener):
        """Download into the file "part" and check it. It becomes runnable only if every check passes."""
        digest, head, done = hashlib.sha256(), b"", 0
        req = urllib.request.Request(app["url"], headers={"User-Agent": "appimagevault"})
        with opener(req, timeout=60) as r, open(part, "wb") as f:
            while True:
                if job["cancel"]:
                    raise RuntimeError("Download cancelled")
                chunk = r.read(262144)
                if not chunk:
                    break
                head = (head + chunk)[:16]
                done += len(chunk)
                if done > app["size"]:
                    raise RuntimeError("Download is larger than GitHub reported; discarded")
                digest.update(chunk)
                f.write(chunk)
                job["done"] = done
        if done != app["size"]:
            raise RuntimeError("Download is incomplete or has changed. Refresh the app list and retry.")
        if app.get("sha256") and digest.hexdigest() != app["sha256"].lower():
            raise RuntimeError("Download check failed: the file was discarded")
        if head[:4] != b"\x7fELF":
            raise RuntimeError("The file is not a Linux program; discarded")
        os.chmod(part, 0o755)

    def download(self, app, job, opener=urllib.request.urlopen):
        """Save to Downloads without installing: no menu entry, no install record, nothing replaced."""
        check_url(app)
        filename = safe_filename(app["asset"])
        folder = downloads_dir()
        os.makedirs(folder, exist_ok=True)
        if shutil.disk_usage(folder).free < app["size"] + 200_000_000:
            raise RuntimeError("Not enough free disk space")
        handle, part = tempfile.mkstemp(prefix=".appimagevault-", suffix=".part", dir=folder)
        os.close(handle)
        try:
            self._fetch(app, job, part, opener)
            stem_, ext = os.path.splitext(filename)
            dest, number = os.path.join(folder, filename), 1
            while True:
                try:  # claim the name first, so a file that already has it is never replaced
                    os.close(os.open(dest, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
                    break
                except FileExistsError:
                    number += 1
                    dest = os.path.join(folder, f"{stem_}-{number}{ext}")
            os.replace(part, dest)
        finally:
            if os.path.exists(part):
                os.remove(part)
        with self.lock:
            self.downloads[app["id"]] = {"path": dest, "version": app["version"], "identity": _identity(dest)}
        return dest

    def downloaded(self):
        """This session's downloads that are still there and unchanged."""
        found = {}
        for app_id, d in list(self.downloads.items()):
            try:
                if _identity(d["path"]) == d["identity"]:
                    found[app_id] = {"file": os.path.basename(d["path"]), "version": d["version"]}
            except OSError:
                pass
        return found

    def open_download(self, app_id):
        """Run a file downloaded in this session. The page names an app, never a file path."""
        if app_id not in self.downloaded():
            return {"ok": False, "message": "That download has moved or changed. Open it from your Downloads folder."}
        return self._start_file(self.downloads[app_id]["path"], app_id)

    def _icon(self, app):
        bundled = polish.icon_file(app["id"])
        if bundled:  # copied, so the menu icon stays if AppImage Vault is removed
            os.makedirs(ICON_DIR, exist_ok=True)
            return shutil.copyfile(bundled, os.path.join(ICON_DIR, slug(app["id"]) + os.path.splitext(bundled)[1]))
        for url in (app.get("app_icon"), app.get("icon")):
            host = urllib.parse.urlparse(url or "").netloc
            if host not in ("appimage.github.io", "avatars.githubusercontent.com"):
                continue
            try:
                req = urllib.request.Request(urllib.parse.quote(url, safe=":/?=&%"), headers={"User-Agent": "appimagevault"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    data = r.read(2_000_000)
                ext = ".png" if data[:4] == b"\x89PNG" else ".jpg" if data[:2] == b"\xff\xd8" else \
                    ".svg" if b"<svg" in data[:1000] else None
                if ext:
                    os.makedirs(ICON_DIR, exist_ok=True)
                    path = os.path.join(ICON_DIR, slug(app["id"]) + ext)
                    with open(path, "wb") as f:
                        f.write(data)
                    return path
            except (OSError, ValueError):
                pass
        return "application-x-executable"

    def _menu_entry(self, app, dest):
        os.makedirs(MENU_DIR, exist_ok=True)
        path = os.path.join(MENU_DIR, f"appimagevault-{slug(app['id'])}.desktop")
        name = re.sub(r"[\x00-\x1f\\]", " ", app["name"])
        quoted = re.sub(r'(["`$\\])', r"\\\1", dest).replace("%", "%%")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f'[Desktop Entry]\nType=Application\nName={name}\nExec="{quoted}" %U\n'
                    f"Icon={self._icon(app)}\nTerminal=false\nCategories=Utility;\nX-AppImageVault-ID={app['id']}\n")
        return path

    def launch(self, app_id=None, filename=None):
        if app_id:
            rec = self.records().get(app_id)
            path = rec and rec["path"]
        else:
            path = next((os.path.join(APPS_DIR, u["file"]) for u in self.unmanaged() if u["file"] == filename), None)
        if not path or not os.path.isfile(path):
            return {"ok": False, "message": "File not found"}
        return self._start_file(path, app_id)

    def _start_file(self, path, app_id):
        log_dir = os.path.join(STATE_DIR, "logs")
        os.makedirs(log_dir, exist_ok=True)
        log = os.path.join(log_dir, slug(os.path.basename(path)) + ".log")
        try:
            with open(log, "wb") as out:
                p = subprocess.Popen([path], cwd=HOME, start_new_session=True, env=system.clean_env(),
                                     stdin=subprocess.DEVNULL, stdout=out, stderr=out)
        except OSError as e:
            return {"ok": False, "message": diagnose.explain(str(e), 1), "log": log}
        try:
            code = p.wait(timeout=LAUNCH_WAIT)
        except subprocess.TimeoutExpired:
            return {"ok": True, "message": "The app is starting. Large apps can take a moment to show a window."}
        if code == 0:
            return {"ok": True, "message": "The app ran and then closed, or handed over to a window already open."}
        with open(log, "rb") as f:
            f.seek(max(os.path.getsize(log) - 20000, 0))
            output = f.read().decode("utf-8", "replace")
        return {"ok": False, "message": diagnose.explain(output, code), "log": log, "app": app_id}

    def _trash(self, path):
        if os.path.isfile(path):
            r = subprocess.run(["gio", "trash", "--", path], capture_output=True, env=system.clean_env()) if shutil.which("gio") else None
            if not r or r.returncode:
                raise RuntimeError(f"Could not move {os.path.basename(path)} to the Trash")

    def uninstall(self, app_id):
        with self.lock:
            all_ = self.records()
            rec = all_.get(app_id)
            if not rec:
                return {"ok": False, "message": "AppImage Vault did not install this app"}
            try:
                self._trash(rec["path"])
            except RuntimeError as e:
                return {"ok": False, "message": str(e)}
            if rec.get("menu") and os.path.isfile(rec["menu"]):
                os.remove(rec["menu"])
            del all_[app_id]
            write_json(self.path, all_)
        return {"ok": True, "message": f"{rec['name']} moved to the Trash"}
