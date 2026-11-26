import io
import json
import os
import shutil
import sys
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isolate  # noqa: E402  (must come before any appimagevault import)
from appimagevault import gui, library, scan  # noqa: E402


def release(tag, repo="me/tool", **kw):
    r = {"draft": False, "prerelease": False, "published_at": "2026-11-01T00:00:00Z", "tag_name": tag,
         "html_url": f"https://github.com/{repo}/releases/tag/{tag}",
         "assets": [{"name": "Tool-x86_64.AppImage", "size": 9, "digest": "sha256:" + "b" * 64,
                     "browser_download_url": f"https://github.com/{repo}/releases/download/{tag}/Tool-x86_64.AppImage"}]}
    r.update(kw)
    return r


def answer(*releases):
    return lambda req, timeout: io.BytesIO(json.dumps(list(releases)).encode())


def refuse(code, headers):
    def opener(req, timeout):
        raise urllib.error.HTTPError(req.full_url, code, "no", headers, None)
    return opener


class Settings(unittest.TestCase):
    def setUp(self):
        shutil.rmtree(isolate.TMP, ignore_errors=True)
        os.makedirs(isolate.HOME)

    def test_settings_are_saved_and_checked(self):
        self.assertFalse(any(library.load_settings().values()))
        gui.Store().post("/api/settings", {"key": "hide_old", "value": True})
        self.assertTrue(gui.Store().state()["settings"]["hide_old"])
        for key, value in (("other", True), ("hide_old", "yes"), (None, None)):
            with self.assertRaises(ValueError):
                library.save_setting(key, value)

    def test_damaged_settings_file_falls_back_to_defaults(self):
        os.makedirs(library.STATE_DIR)
        for text in ("not json", "[1]", '{"hide_old": "yes"}'):
            with open(os.path.join(library.STATE_DIR, "settings.json"), "w") as f:
                f.write(text)
            self.assertFalse(any(library.load_settings().values()), text)

    def test_update_check_sends_no_login_when_there_is_none(self):
        seen = []

        def opener(req, timeout):
            seen.append(req)
            return answer(release("v3", prerelease=True), release("v2"))(req, timeout)

        fresh = scan.latest_release({"id": "me/tool"}, None, opener)
        self.assertEqual((fresh["version"], fresh["sha256"]), ("v2", "b" * 64))
        self.assertIsNone(seen[0].get_header("Authorization"))
        self.assertIsNone(scan.latest_release({"id": "me/tool"}, None, answer(release("v4", draft=True))))

    def test_request_limit_is_reported_without_waiting(self):
        with self.assertRaises(scan.LimitReached):
            scan.latest_release({"id": "me/tool"}, None, refuse(403, {"x-ratelimit-remaining": "0"}))

    def check(self, results):
        """Run check_updates for two pretend installs, with the given result for each."""
        store = gui.Store()
        apps = [{"id": f"me/{n}", "version": "v1", "url": f"https://github.com/me/{n}/releases/download/v1/a.AppImage"}
                for n in ("one", "two")]
        store.catalog = {"generated": 5, "apps": apps}
        store.lib.records = lambda: {a["id"]: {"version": "v1"} for a in apps}

        def latest(app, tok):
            result = results[app["id"]]
            if isinstance(result, Exception):
                raise result
            return {"version": result, "url": f"https://github.com/{app['id']}/releases/download/{result}/a.AppImage"}

        with mock.patch.object(scan, "latest_release", latest), mock.patch.object(scan, "optional_token", lambda: None):
            return store.check_updates()

    def test_never_says_up_to_date_when_something_was_not_checked(self):
        self.assertEqual(self.check({"me/one": "v1", "me/two": "v1"})["message"], "Everything is up to date")
        self.assertEqual(self.check({"me/one": "v2", "me/two": "v1"})["message"], "1 update available")
        for failure in (scan.LimitReached("x"), OSError("offline")):
            message = self.check({"me/one": "v1", "me/two": failure})["message"]
            self.assertIn("Checked 1 of 2", message)
            self.assertNotIn("up to date", message)
        self.assertFalse(self.check({"me/one": OSError(), "me/two": OSError()})["ok"])

    def test_update_results_survive_a_restart(self):
        newer = dict(library.load_catalog(), checked=-1)
        library.save_catalog(newer)
        self.assertEqual(library.load_catalog()["checked"], -1)


if __name__ == "__main__":
    unittest.main()
