"""The store window: a stdlib HTTP server on 127.0.0.1, protected by a random token."""
import json
import os
import platform
import secrets
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import __version__, config, library, polish, remote, scan, system

HERE = os.path.dirname(os.path.abspath(__file__))
ICON = os.path.join(HERE, "data", "appimagevault.svg")


def system_info():
    try:
        glibc = os.confstr("CS_GNU_LIBC_VERSION").split()[-1]
    except (AttributeError, OSError, ValueError, IndexError):
        glibc = None
    return {"arch": platform.machine(), "glibc": glibc}


# Picks that are not on GitHub. The browser downloads them from the maker; AppImage Vault only keeps the address.
EXTERNAL = {"epic-games-launcher":
            "https://launcher-public-service-prod06.ol.epicgames.com/launcher/api/installer/download/EpicGamesLauncher-x86_64.AppImage"}


class Store:
    def __init__(self):
        self.lib = library.Library()
        self.catalog = polish.apply(library.load_catalog())
        self.refresh = {"running": False, "message": "", "error": False}

    def app(self, app_id):
        return next((a for a in self.catalog["apps"] if a["id"] == app_id), None)

    def state(self):
        return {"installed": self.lib.installed(), "unmanaged": self.lib.unmanaged(),
                "jobs": self.lib.jobs, "downloads": self.lib.downloaded(), "refresh": self.refresh, "system": system_info(), "can_report": bool(config.REPORT_URL), "can_support": bool(config.SUPPORT_URL), "published_list": bool(config.CATALOG_URL), "contribute": bool(self.contribute_links()), "generated": self.catalog["generated"], "version": __version__, "settings": library.load_settings()}

    def start_refresh(self, quiet=False):
        """Get a newer app list in the background. A quiet refresh shows no messages, not even when offline."""
        if self.refresh["running"]:
            return {"ok": False, "message": "A refresh is already running"}

        def say(message, error=False):
            if not quiet:
                self.refresh.update(message=message, error=error)

        self.refresh.update(running=True, error=False, message="")
        say("Starting")

        def work():
            try:
                if config.CATALOG_URL:
                    say("Downloading the latest app list")
                    cat = remote.fetch(config.CATALOG_URL)
                else:
                    cat, _ = scan.run(say)
                if cat["generated"] <= self.catalog["generated"]:
                    self.catalog["fetched"] = int(time.time())
                    library.save_catalog(self.catalog)
                    say("You already have the latest app list")
                    self.refresh["running"] = False
                    return
                if len(cat["apps"]) < len(self.catalog["apps"]) * 0.7:
                    raise RuntimeError("the scan came back incomplete, so the old app list was kept")
                cat["fetched"] = int(time.time())
                library.save_catalog(cat)
                self.catalog = polish.apply(cat)
                say(f"App list updated: {len(self.catalog['apps']):,} apps")
            except Exception as e:  # shown in the page
                say(f"Refresh failed: {e}", error=True)
            self.refresh["running"] = False

        threading.Thread(target=work, daemon=True).start()
        return {"ok": True, "message": "Downloading the latest app list" if config.CATALOG_URL else
                "Refreshing the app list. This can take a while."}

    def refresh_if_old(self):
        """Download the published list at most once a day, when the store opens."""
        if config.CATALOG_URL and time.time() - self.catalog.get("fetched", 0) > 86400:
            self.start_refresh(quiet=True)

    def check_updates(self):
        """Ask GitHub about installed apps only. A login is not needed."""
        records = self.lib.records()
        if not records:
            return {"ok": True, "message": "No AppImage Vault installs to check yet"}
        tok, checked, limited = scan.optional_token(), set(), False
        for app_id in records:
            app = self.app(app_id)
            if not app:
                continue
            try:
                fresh = scan.latest_release(app, tok)
                if fresh:
                    library.check_url(dict(app, **fresh))
                    app.update(fresh)
                    checked.add(app_id)
            except scan.LimitReached:
                limited = True
                break
            except Exception:  # one unreachable project must not stop the others
                pass
        if checked:
            library.save_catalog(self.catalog)
        updates = sum(1 for k in checked if self.app(k)["version"] != records[k]["version"])
        found = f"{updates} update{'s' if updates != 1 else ''} available"
        if len(checked) == len(records):
            return {"ok": True, "message": found if updates else "Everything is up to date"}
        message = f"Checked {len(checked)} of {len(records)} installed apps. "
        message += found + " among them." if updates else "No updates found among them."
        if limited:
            message += " GitHub's request limit was reached. Try again in about an hour."
        else:
            message += " The others could not be checked."
        return {"ok": bool(checked), "message": message}

    def contribute_links(self):
        base = config.PROJECT_URL.rstrip("/")
        if not base.startswith("https://github.com/"):
            return {}
        return {"add": base + "/blob/HEAD/CONTRIBUTING.md#add-your-app",
                "help": base + "/blob/HEAD/CONTRIBUTING.md#help-build-appimage-vault",
                "problem": base + "/issues/new/choose", "project": base}

    def open_link(self, app_id, which):
        if app_id == "about" and which == "license":
            system.open_external("https://www.gnu.org/licenses/gpl-3.0.html")
            return {"ok": True, "message": "Opened in your browser"}
        if app_id == "about" and which == "support" and config.SUPPORT_URL:
            system.open_external(config.SUPPORT_URL)
            return {"ok": True, "message": "Opened in your browser"}
        if app_id == "contribute":
            link = self.contribute_links().get(which)
            if not link:
                return {"ok": False, "message": "Coming soon"}
            system.open_external(link)
            return {"ok": True, "message": "Opened in your browser"}
        if which == "external" and app_id in EXTERNAL:
            system.open_external(EXTERNAL[app_id])
            return {"ok": True, "message": "Opened the maker's download in your browser"}
        app = self.app(app_id)
        if not app:
            return {"ok": False, "message": "Unknown app"}
        url = {"repo": f"https://github.com/{app['id']}", "release": app["release_url"],
               "home": app["homepage"]}.get(which)
        if which == "report" and config.REPORT_URL:
            url = config.REPORT_URL + "?" + urllib.parse.urlencode(
                {"template": "report-listing.yml", "title": f"Listing report: {app['id']}", "repo": app["id"]})
        if not url or urllib.parse.urlparse(url).scheme not in ("http", "https"):
            return {"ok": False, "message": "No web link available"}
        system.open_external(url)
        return {"ok": True, "message": "Opened in your browser"}

    def post(self, path, req):
        app_id = str(req.get("id", ""))
        if path == "/api/install":
            app = self.app(app_id)
            return self.lib.start(app) if app else {"ok": False, "message": "Unknown app"}
        if path == "/api/download":
            app = self.app(app_id)
            return self.lib.start(app, "download") if app else {"ok": False, "message": "Unknown app"}
        if path == "/api/opendownload":
            return self.lib.open_download(app_id)
        if path == "/api/showdownload":
            os.makedirs(library.downloads_dir(), exist_ok=True)
            system.open_external(library.downloads_dir())
            return {"ok": True, "message": "Opening your Downloads folder"}
        if path == "/api/cancel":
            return self.lib.cancel(app_id)
        if path == "/api/uninstall":
            return self.lib.uninstall(app_id)
        if path == "/api/launch":
            return self.lib.launch(app_id or None, str(req.get("file", "")))
        if path == "/api/open":
            return self.open_link(app_id, req.get("which"))
        if path == "/api/refresh":
            return self.start_refresh()
        if path == "/api/settings":
            return {"ok": True, "message": "Saved", "settings": library.save_setting(req.get("key"), req.get("value"))}
        if path == "/api/updates":
            return self.check_updates()
        if path == "/api/folder":
            os.makedirs(library.APPS_DIR, exist_ok=True)
            system.open_external(library.APPS_DIR)
            return {"ok": True, "message": "Opening App Images"}
        return None


def make_server(store, token, port=0):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, body, ctype="application/json", code=200):
            b = body if isinstance(body, bytes) else body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            if ctype.startswith("text/html"):
                self.send_header("Content-Security-Policy",
                                 "default-src 'none'; connect-src 'self'; style-src 'unsafe-inline'; "
                                 "script-src 'unsafe-inline'; img-src https://avatars.githubusercontent.com "
                                 "https://appimage.github.io data:; base-uri 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(b)

        def _authorized(self, u):
            host_ok = self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost")
            given = urllib.parse.parse_qs(u.query).get("t", [""])[0]
            return host_ok and secrets.compare_digest(given.encode(), token.encode())

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            if not self._authorized(u):
                return self._send("forbidden", "text/plain", 403)
            if u.path == "/":
                with open(os.path.join(HERE, "data", "page.html"), "rb") as f:
                    page = f.read()
                with open(ICON, "rb") as f:  # our own artwork, shown inline in the header
                    page = page.replace(b"<!--logo-->", f.read(), 1)
                return self._send(page, "text/html; charset=utf-8")
            if u.path == "/api/catalog":
                return self._send(json.dumps(store.catalog))
            if u.path == "/api/state":
                return self._send(json.dumps(store.state()))
            self._send("not found", "text/plain", 404)

        def do_POST(self):
            u = urllib.parse.urlparse(self.path)
            if not self._authorized(u):
                return self._send("forbidden", "text/plain", 403)
            try:
                n = int(self.headers.get("Content-Length", 0))
                req = json.loads(self.rfile.read(max(0, min(n, 4096))) or b"{}")
                if not isinstance(req, dict):
                    raise ValueError
            except ValueError:
                return self._send(json.dumps({"ok": False, "message": "bad request"}), code=400)
            try:
                res = store.post(u.path, req)
            except Exception as e:
                res = {"ok": False, "message": str(e)}
            if res is None:
                return self._send("not found", "text/plain", 404)
            self._send(json.dumps(res))

    return ThreadingHTTPServer(("127.0.0.1", port), H)


def run(prefer="auto"):
    token = secrets.token_urlsafe(16)
    library.migrate_old_data()
    store = Store()
    store.refresh_if_old()
    srv = make_server(store, token)
    url = f"http://127.0.0.1:{srv.server_port}/?t={token}"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    from . import window
    try:
        if window.show(url, ICON, prefer) != "qt":
            print(f"AppImage Vault: {url}\n(Ctrl+C to quit)", flush=True)
            threading.Event().wait()
    except KeyboardInterrupt:
        pass
    srv.shutdown()
    return 0
