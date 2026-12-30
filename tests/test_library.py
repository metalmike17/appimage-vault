import sys
import tarfile
import time
import re
import gzip, hashlib, io, json, os, re, shutil, tempfile, threading, unittest, urllib.error, urllib.request
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isolate  # noqa: E402  (must come before any appimagevault import)
TMP = isolate.TMP
from appimagevault import diagnose, gui, library, polish, remote, scan, system

BODY = b"\x7fELF" + b"x" * 5000


def app(**kw):
    a = {"id": "me/tool", "name": "tool", "owner": "me", "asset": "Tool-1.0-x86_64.AppImage", "version": "v1",
         "size": len(BODY), "sha256": hashlib.sha256(BODY).hexdigest(), "icon": None, "app_icon": None,
         "url": "https://github.com/me/tool/releases/download/v1/Tool-1.0-x86_64.AppImage"}
    a.update(kw)
    return a


def serve(data):
    return lambda req, timeout: io.BytesIO(data)


class T(unittest.TestCase):
    def setUp(self):
        shutil.rmtree(TMP, ignore_errors=True)
        os.makedirs(isolate.HOME)  # the temporary home folder
        self.lib = library.Library()

    def install(self, a, data=BODY):
        return self.lib.install(a, {"cancel": False}, serve(data))

    def test_install_and_menu(self):
        self.assertTrue(self.install(app()))
        rec = self.lib.records()["me/tool"]
        self.assertTrue(os.access(rec["path"], os.X_OK))
        self.assertIn(f'Exec="{rec["path"]}" %U', open(rec["menu"]).read())
        if shutil.which("desktop-file-validate"):
            self.assertEqual(os.system(f"desktop-file-validate '{rec['menu']}'"), 0)

    def download(self, a, data=BODY):
        return self.lib.download(a, {"cancel": False}, serve(data))

    def test_download_only_is_not_managed(self):
        path = self.download(app())
        self.assertEqual(path, os.path.join(isolate.HOME, "Downloads", app()["asset"]))
        self.assertTrue(os.access(path, os.X_OK))
        self.assertEqual(self.lib.records(), {})
        self.assertFalse(os.path.exists(library.MENU_DIR) or os.path.exists(library.APPS_DIR))
        self.assertEqual(self.lib.downloaded(), {"me/tool": {"file": app()["asset"], "version": "v1"}})

    def test_download_only_never_overwrites(self):
        folder = library.downloads_dir()
        os.makedirs(folder)
        mine = os.path.join(folder, app()["asset"])
        open(mine, "w").write("mine")
        os.symlink("/nowhere", os.path.join(folder, "Tool-1.0-x86_64-2.AppImage"))
        self.assertEqual(os.path.basename(self.download(app())), "Tool-1.0-x86_64-3.AppImage")
        self.assertEqual(open(mine).read(), "mine")

    def test_bad_or_cancelled_download_only_leaves_nothing(self):
        for a, data in [(app(sha256="0" * 64), BODY), (app(), BODY[:-1]), (app(), BODY + b"x"),
                        (app(sha256=None, size=4), b"<htm")]:
            with self.assertRaises(RuntimeError):
                self.download(a, data)
        with self.assertRaises(RuntimeError):
            self.lib.download(app(), {"cancel": True}, serve(BODY))
        with self.assertRaises(ValueError):
            self.download(app(url="https://evil.test/a.AppImage"))
        self.assertEqual(os.listdir(library.downloads_dir()), [])
        self.assertEqual(self.lib.downloaded(), {})

    def test_open_download_only_runs_the_unchanged_file(self):
        self.assertFalse(self.lib.open_download("me/tool")["ok"])
        path = self.download(app())
        with mock.patch.object(library.Library, "_start_file", lambda s, p, i: {"ok": True, "path": p}):
            self.assertEqual(self.lib.open_download("me/tool")["path"], path)
            os.remove(path)
            open(path, "w").write("something else")
            self.assertFalse(self.lib.open_download("me/tool")["ok"])
            os.remove(path)
            self.assertFalse(self.lib.open_download("me/tool")["ok"])

    def test_downloads_folder_follows_the_desktop_setting(self):
        config = os.environ["XDG_CONFIG_HOME"]
        os.makedirs(config, exist_ok=True)
        for value, want in [("$HOME/Files", os.path.join(isolate.HOME, "Files")), ("/data/dl", "/data/dl"),
                            ("$HOME/", os.path.join(isolate.HOME, "Downloads")),
                            ("relative", os.path.join(isolate.HOME, "Downloads"))]:
            with open(os.path.join(config, "user-dirs.dirs"), "w") as f:
                f.write(f'# comment\nXDG_DOWNLOAD_DIR="{value}"\n')
            self.assertEqual(library.downloads_dir(), want)

    def test_bad_downloads_leave_nothing(self):
        for a, data in [(app(sha256="0" * 64), BODY), (app(), BODY[:-1]), (app(), BODY + b"x"),
                        (app(sha256=None, size=4), b"<htm")]:
            with self.assertRaises(RuntimeError):
                self.install(a, data)
        self.assertEqual(os.listdir(library.APPS_DIR), [])
        self.assertEqual(self.lib.records(), {})

    def test_foreign_urls_rejected(self):
        for url in ["http://github.com/me/tool/releases/download/v1/a.AppImage",
                    "https://evil.test/me/tool/releases/download/v1/a.AppImage",
                    "https://github.com/other/tool/releases/download/v1/a.AppImage",
                    "https://github.com/me/tool/releases/download/%2e%2e/%2e%2e/x.AppImage"]:
            with self.assertRaises(ValueError):
                library.check_url(app(url=url))

    def test_never_overwrites_existing_file(self):
        os.makedirs(library.APPS_DIR)
        mine = os.path.join(library.APPS_DIR, app()["asset"])
        open(mine, "w").write("mine")
        self.install(app())
        self.assertEqual(open(mine).read(), "mine")
        self.assertNotEqual(self.lib.records()["me/tool"]["path"], mine)
        self.assertEqual([u["file"] for u in self.lib.unmanaged()], [app()["asset"]])
        self.assertFalse(self.lib.uninstall("someone/else")["ok"])

    def test_filename_is_contained(self):
        self.assertEqual(library.safe_filename("../../.x y.AppImage"), "x-y.AppImage")
        with self.assertRaises(ValueError):
            library.safe_filename("run.sh")

    def test_uninstall(self):
        self.install(app())
        rec = self.lib.records()["me/tool"]
        with mock.patch.object(library.Library, "_trash", lambda s, p: os.remove(p)):
            self.assertTrue(self.lib.uninstall("me/tool")["ok"])
        self.assertFalse(os.path.exists(rec["path"]) or os.path.exists(rec["menu"]))

    def test_server_needs_token(self):
        srv = gui.make_server(gui.Store(), "secret")
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_port}"
        for bad in ["/", "/api/catalog?t=nope"]:
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(base + bad)
        self.assertIn(b"AppImage Vault", urllib.request.urlopen(base + "/?t=secret").read())
        r = urllib.request.urlopen(base + "/api/install?t=secret", data=b'{"id":"no/such"}')
        self.assertFalse(json.load(r)["ok"])
        srv.shutdown()
        srv.server_close()

    def test_scan_retries_cut_off_reply(self):
        import http.client
        replies = [http.client.IncompleteRead(b"half"), io.BytesIO(b'{"ok": 1}')]

        def fake(req, timeout):
            r = replies.pop(0)
            if isinstance(r, Exception):
                raise r
            return r

        with mock.patch("urllib.request.urlopen", fake), mock.patch("time.sleep"):
            self.assertEqual(scan._request("https://api.github.com/x", "t"), {"ok": 1})

    def test_partial_github_data_is_retried_not_used(self):
        def fake(url, tok, body=None):
            names = re.findall(r'name:"(r[a-c])"', json.loads(body)["query"])
            data = {f"r{i}": {"nameWithOwner": "o/" + n} for i, n in enumerate(names)}
            errors = [{"type": "RESOURCE_LIMITS_EXCEEDED", "path": [f"r{i}", "releases"]}
                      for i, n in enumerate(names) if n == "rc" or (n == "rb" and len(names) > 1)]
            return {"data": data, "errors": errors}

        with mock.patch.object(scan, "_request", fake):
            out, failed = scan.details("t", ["o/ra", "o/rb", "o/rc"])
        self.assertEqual(sorted(r["nameWithOwner"] for r in out), ["o/ra", "o/rb"])
        self.assertEqual([f[0] for f in failed], ["o/rc"])

    def test_external_pick_only_opens_the_fixed_address(self):
        opened = []
        store = gui.Store()
        with mock.patch.object(system, "open_external", opened.append):
            self.assertTrue(store.open_link("epic-games-launcher", "external")["ok"])
            self.assertFalse(store.open_link("someone/else", "external")["ok"])
        self.assertEqual(opened, [gui.EXTERNAL["epic-games-launcher"]])

    def test_bundled_icon_replaces_the_profile_picture(self):
        cat = {"apps": [{"id": i, "name": "x", "desc": "", "category": "Games", "app_icon": None}
                        for i in ("metalmike17/protonmd", "someone/else")]}
        polish.apply(cat)
        self.assertTrue(cat["apps"][0]["app_icon"].startswith("data:image/svg+xml;base64,"))
        self.assertIsNone(cat["apps"][1]["app_icon"])
        path = self.lib._icon({"id": "metalmike17/protonmd", "app_icon": cat["apps"][0]["app_icon"],
                               "icon": "https://avatars.githubusercontent.com/u/1"})
        with open(path, "rb") as got, open(polish.icon_file("metalmike17/protonmd"), "rb") as want:
            self.assertEqual(got.read(), want.read())

    def test_beta_apps_are_labelled_and_png_icons_work(self):
        cat = {"apps": [{"id": i, "name": "x", "desc": "", "category": "Games"}
                        for i in ("metalmike17/Ghostwire-OSINT", "metalmike17/diskmd")]}
        polish.apply(cat)
        self.assertIn("beta", cat["apps"][0]["beta"])
        self.assertIsNone(cat["apps"][1]["beta"])
        self.assertTrue(cat["apps"][0]["app_icon"].startswith("data:image/png;base64,"))
        self.assertTrue(self.lib._icon(cat["apps"][0]).endswith(".png"))

    def test_pinned_picks_are_in_the_list(self):
        with open(os.path.join(os.path.dirname(library.BUNDLED), "page.html"), encoding="utf-8") as f:
            pinned = re.findall(r"'([\w.-]+/[\w.-]+)'", f.read().split("const PINNED=[", 1)[1].split("]", 1)[0])
        ids = {a["id"] for a in library._read(library.BUNDLED, {})["apps"]}
        self.assertTrue(pinned)
        self.assertEqual([i for i in pinned if i not in ids], [])

    def test_installs_from_the_earlier_name_are_kept(self):
        old = os.path.join(library.DATA_HOME, "old-data")
        menu = os.path.join(library.MENU_DIR, "old-entry.desktop")
        os.makedirs(os.path.join(old, "icons"))
        os.makedirs(library.MENU_DIR)
        with open(menu, "w") as f:
            f.write(f"[Desktop Entry]\nIcon={old}/icons/a.png\nX-LinuxLoot-ID=a/b\n")
        library.write_json(os.path.join(old, "installed.json"), {"a/b": {"menu": menu, "path": "/x"}})
        self.assertTrue(library.migrate_old_data("old-data"))
        self.assertEqual(list(library.Library().records()), ["a/b"])
        with open(menu) as f:
            text = f.read()
        self.assertIn(f"Icon={library.STATE_DIR}/icons/a.png", text)
        self.assertIn("X-AppImageVault-ID=a/b", text)
        self.assertFalse(library.migrate_old_data("old-data"))

    def test_update_replaces_an_earlier_menu_entry(self):
        self.install(app())
        rec = self.lib.records()["me/tool"]
        earlier = os.path.join(library.MENU_DIR, "earlier-name.desktop")
        os.rename(rec["menu"], earlier)
        library.write_json(self.lib.path, {"me/tool": dict(rec, menu=earlier)})
        self.install(app(version="v2"))
        self.assertFalse(os.path.exists(earlier))
        self.assertTrue(os.path.isfile(self.lib.records()["me/tool"]["menu"]))

    def test_generic_project_names_use_the_publisher(self):
        self.assertEqual(polish.own_name("music-assistant/desktop-app", "desktop-app"), "Music Assistant")
        self.assertEqual(polish.own_name("nextcloud-releases/desktop", "desktop"), "Nextcloud")
        self.assertEqual(polish.own_name("me/photo-tool", "photo-tool"), "Photo Tool")

    def test_community_builds_are_labelled(self):
        for repo in ("pkgforge-dev/ghostty-appimage", "ivan-hc/Steam-appimage", "someone/Firefox-AppImage"):
            self.assertTrue(polish.is_community_build(repo), repo)
        for repo in ("AppImage/appimagetool", "TheAssassin/AppImageLauncher", "localsend/localsend", "me/appimage-updater"):
            self.assertFalse(polish.is_community_build(repo), repo)

    def test_am_catalog_is_read_as_text(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as t:
            for path, text in [("programs/x86_64-appimages", "\u25c6 one : x\n\u25c6 two : y\n"),
                               ("programs/x86_64/one", 'SITE="me/one"\nrm -rf /'),
                               ("programs/x86_64/two", "SITE=https://example.org/two"),
                               ("programs/x86_64/unlisted", "SITE=me/unlisted")]:
                info = tarfile.TarInfo("AM-main/" + path)
                info.size = len(text.encode())
                t.addfile(info, io.BytesIO(text.encode()))
        self.assertEqual(scan.am_names(buf.getvalue()), {"me/one": "me/one"})

    def test_code_names_become_readable(self):
        self.assertEqual(polish.pretty("my-photo-tool"), "My Photo Tool")
        self.assertEqual(polish.pretty("yt-dlp-gui"), "YT DLP GUI")
        self.assertEqual(polish.pretty("history-for-linux"), "History")
        self.assertEqual(polish.pretty("cool-app-desktop"), "Cool")
        self.assertEqual(polish.pretty("GDevelop"), "GDevelop")
        self.assertEqual(polish.pretty("privacy.sexy"), "privacy.sexy")
        self.assertEqual(polish.pretty("darktable"), "darktable")

    def test_home_collections_point_at_current_apps(self):
        with open(os.path.join(os.path.dirname(library.BUNDLED), "page.html"), encoding="utf-8") as f:
            block = f.read().split("const COLLECTIONS={", 1)[1].split("const KNOWN=", 1)[0]
        wanted = [i.lower() for i in re.findall(r"'([\w.-]+/[\w.-]+)'", block)]
        apps = {a["id"].lower(): a for a in library._read(library.BUNDLED, {})["apps"]}
        self.assertEqual([i for i in wanted if i not in apps], [])
        self.assertEqual([i for i in wanted if time.time() - apps[i]["released"] > scan.STALE_DAYS * 86400], [])

    def test_descriptions_from_the_feed_are_plain_text(self):
        self.assertEqual(scan.plain_text("<p>A &amp; B<br/>  tool</p>"), "A & B tool")
        self.assertEqual(scan.plain_text(None), "")

    def test_komi_lists_are_filtered_and_optional(self):
        def reply(url, *a, **k):
            if "git/trees" in url:
                return {"tree": [{"path": "cached-data/feed/linux.json"}, {"path": "scripts/x.py"}]}
            return {"repositories": [{"fullName": "A/App"}, {"fullName": "a/app"}, {"fullName": "../x/y"}, {}]}
        with mock.patch.object(scan, "_request", reply):
            self.assertEqual(scan.komi(), {"a/app": "A/App"})
        with mock.patch.object(scan, "_request", side_effect=OSError("offline")):
            self.assertEqual(scan.komi(), {})

    def test_renamed_projects_are_kept(self):
        reply = {"data": {"r0": {"nameWithOwner": "new/name"}}}
        cache = {}
        with mock.patch.object(scan, "_request", lambda *a, **k: reply):
            out, failed = scan.details("t", ["old/name"], cache=cache)
        self.assertEqual((len(out), failed), (1, []))
        self.assertEqual(cache["old/name"]["nameWithOwner"], "new/name")

    def test_word_appimage_is_not_graphics(self):
        self.assertNotEqual(scan.categorize("tool", "tool to generate an AppImage"), "Graphics")
        self.assertEqual(scan.categorize("viewer", "an image viewer"), "Graphics")

    def test_categories_weigh_tags_over_a_stray_word(self):
        self.assertEqual(scan.categorize("deck", "Wrapper written in code", ["emulation", "gaming"], ["Development"]), "Games")
        self.assertEqual(scan.categorize("x", "Open source code for a music player"), "Media")
        self.assertEqual(scan.categorize("x", "a thing"), "Utilities")

    def test_namesakes_are_marked(self):
        cat = {"apps": [{"id": i, "name": "studio", "desc": "", "category": "Utilities"} for i in ("a/studio", "b/studio")]}
        polish.apply(cat)
        self.assertEqual(cat["apps"][0]["namesakes"], ["b/studio"])
        self.assertTrue(cat["apps"][0]["shared"])
        cat["apps"][0]["stars"], cat["apps"][1]["stars"] = 50000, 30
        polish.apply(cat)
        self.assertEqual([a["shared"] for a in cat["apps"]], [False, True])

    def test_names_and_descriptions_are_tidied(self):
        cat = {"apps": [dict(a, category="Utilities") for a in [
            {"id": "localsend/localsend", "name": "localsend", "desc": "x"},
            {"id": "a/my-tool", "name": "my-tool", "desc": ":tv:  \U0001F3AE A   player"},
            {"id": "b/c", "name": "c", "desc": "\u4e3a tool"}]]}
        polish.apply(cat)
        self.assertEqual([a["name"] for a in cat["apps"]], ["LocalSend", "My Tool", "C"])
        self.assertEqual([a["desc"] for a in cat["apps"][1:]], ["A player", "\u4e3a tool"])

    def test_failure_advice(self):
        self.assertIn("FUSE 2", diagnose.explain("dlopen(): error loading libfuse.so.2", 127))
        self.assertIn("libxyz.so.1", diagnose.explain("error while loading shared libraries: libxyz.so.1: cannot open", 127))
        self.assertIn("newer version", diagnose.explain("version `GLIBC_2.99' not found", 1))
        self.assertIn("error code 3", diagnose.explain("boom", 3))

    def test_launch_reports_a_failing_app(self):
        os.makedirs(library.APPS_DIR)
        path = os.path.join(library.APPS_DIR, "Broken.AppImage")
        with open(path, "w") as f:
            f.write("#!/bin/sh\necho 'error while loading shared libraries: libnope.so: gone' >&2\nexit 127\n")
        os.chmod(path, 0o755)
        result = self.lib.launch(filename="Broken.AppImage")
        self.assertFalse(result["ok"])
        self.assertIn("libnope.so", result["message"])
        self.assertTrue(os.path.isfile(result["log"]))

    def test_update_replaces_the_old_version(self):
        self.install(app())
        old = self.lib.records()["me/tool"]["path"]
        newer = app(version="v2", asset="Tool-2.0-x86_64.AppImage",
                    url="https://github.com/me/tool/releases/download/v2/Tool-2.0-x86_64.AppImage")
        with mock.patch.object(library.Library, "_trash", lambda s, p: os.remove(p)):
            self.install(newer)
        rec = self.lib.records()["me/tool"]
        self.assertEqual(rec["version"], "v2")
        self.assertTrue(os.path.exists(rec["path"]))
        self.assertFalse(os.path.exists(old))

    def test_published_list_is_checked(self):
        good = app(desc="d", category="Games", release_url="https://github.com/me/tool/releases/tag/v1",
                   stars=1, downloads=1, score=1.0, released=1, icon="https://evil.test/x.png")
        bad = [dict(good, id="me/two"), dict(good, url="https://evil.test/a.AppImage"), dict(good, sha256="zz"),
               dict(good, stars="<img>"), dict(good, release_url="https://evil.test/"), "junk"]
        data = json.dumps({"generated": 100, "apps": [good, dict(good)] + bad})
        cat = remote.parse(data, minimum=1)
        self.assertEqual([a["id"] for a in cat["apps"]], ["me/tool"])
        self.assertIsNone(cat["apps"][0]["icon"])
        with self.assertRaises(ValueError):
            remote.parse(data, minimum=2)
        with self.assertRaises(ValueError):
            remote.fetch("http://example.test/catalog.json")
        packed = lambda *a, **k: io.BytesIO(gzip.compress(data.encode()))
        self.assertEqual(remote.fetch("https://example.test/c.gz", 1, packed), cat)
        with mock.patch.object(remote, "LIMIT", 300), self.assertRaisesRegex(ValueError, "large"):
            remote.fetch("https://example.test/c.gz", 1, lambda *a, **k: io.BytesIO(gzip.compress(b" " * 301)))

    def test_other_programs_do_not_get_packaged_libraries(self):
        env = {"LD_LIBRARY_PATH": "/tmp/_MEI/lib", "LD_LIBRARY_PATH_ORIG": "/x/usr/lib/fallback:/opt/lib", "APPDIR": "/x",
               "QT_PLUGIN_PATH": "/x/plugins", "HOME": "/h", "_PYI_ARCHIVE_FILE": "/x/app",
               "_PYI_PARENT_PROCESS_LEVEL": "1", "PYSIDE6_OPTION_PYTHON_ENUM": "True"}
        with mock.patch.object(system, "packaged", lambda: True):
            self.assertEqual(system.clean_env(env), {"LD_LIBRARY_PATH": "/opt/lib", "HOME": "/h"})
        with mock.patch.object(system, "packaged", lambda: False):
            self.assertEqual(system.clean_env(env), env)

    def test_packaged_fallback_uses_the_default_browser(self):
        from appimagevault import window
        with mock.patch.object(window.webbrowser, "open") as python_way, \
                mock.patch.object(system, "open_external") as desktop_way:
            with mock.patch.object(system, "packaged", lambda: True):
                window.open_in_browser("http://127.0.0.1:1/")
                desktop_way.assert_called_once_with("http://127.0.0.1:1/")
                python_way.assert_not_called()
                desktop_way.side_effect = FileNotFoundError
                window.open_in_browser("http://127.0.0.1:1/")
                python_way.assert_called_once()
            with mock.patch.object(system, "packaged", lambda: False):
                window.open_in_browser("http://127.0.0.1:1/")
                self.assertEqual(python_way.call_count, 2)

    def test_pick_asset(self):
        names = ["a-aarch64.AppImage", "a-arm64.AppImage", "a.AppImage.zsync", "a-x86_64.AppImage"]
        self.assertEqual(scan.pick_asset([{"name": n} for n in names])["name"], "a-x86_64.AppImage")
        self.assertIsNone(scan.pick_asset([{"name": "a-arm64.AppImage"}]))


if __name__ == "__main__":
    unittest.main()
