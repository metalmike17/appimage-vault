import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isolate  # noqa: E402,F401  (must come before any appimagevault import)
import check_submission  # noqa: E402
from appimagevault import community, config, gui, library, polish, scan, system  # noqa: E402

ENTRY = {"repo": "Jane/Cool-Tool", "name": "Cool Tool", "description": "Does a thing.", "category": "Utilities"}
PATH = "appimagevault/data/community/apps/jane__cool-tool.json"
FOUND = {"id": "Jane/Cool-Tool", "sha256": "a" * 64, "prerelease": False}


class Submissions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def put(self, path, content):
        full = os.path.join(self.tmp, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(content if isinstance(content, bytes) else json.dumps(content).encode())

    def check(self, changed=(PATH,), author="Jane", find=lambda repo: FOUND):
        return check_submission.check(self.tmp, list(changed), author, find=find)

    def test_good_submission_by_the_owner(self):
        self.put(PATH, dict(ENTRY, submitted_by="jane"))
        errors, notes = self.check()
        self.assertEqual(errors, [])
        self.assertIn("ownership confirmed", " ".join(notes))

    def test_someone_else_is_flagged_and_cannot_claim_to_be_the_owner(self):
        self.put(PATH, ENTRY)
        self.assertIn("NOT confirmed", " ".join(self.check(author="mallory")[1]))
        self.put(PATH, dict(ENTRY, submitted_by="Jane"))
        self.assertIn("submitted_by", " ".join(self.check(author="mallory")[0]))

    def test_bad_entries_are_rejected(self):
        for bad in (dict(ENTRY, name="x\nExec=evil"), dict(ENTRY, category="Malware"), dict(ENTRY, extra=1),
                    dict(ENTRY, repo="../../x"), dict(ENTRY, description="x" * 201), dict(ENTRY, beta="yes"),
                    dict(ENTRY, repo="other/name"), [ENTRY], b"not json", b"x" * 9000):
            self.put(PATH, bad)
            self.assertTrue(self.check()[0], bad)

    def test_no_appimage_or_blocked_fails(self):
        self.put(PATH, ENTRY)
        self.assertIn("no compatible", " ".join(self.check(find=lambda r: None)[0]))
        with mock.patch.object(community, "blocked", lambda *a: {"jane/cool-tool"}):
            self.assertIn("block list", " ".join(self.check()[0]))

    def test_links_to_other_files_are_refused(self):
        full = os.path.join(self.tmp, PATH)
        os.makedirs(os.path.dirname(full))
        os.symlink("/etc/passwd", full)
        self.assertIn("links", " ".join(self.check()[0]))

    def test_changes_to_the_checks_are_pointed_out(self):
        self.assertIn("proves nothing", " ".join(self.check([".github/workflows/check-submission.yml"])[1]))

    def test_unsafe_icons_are_rejected(self):
        self.assertEqual(community.icon_problems(b'<svg><use href="#a"/><rect fill="url(#g)"/></svg>', ".svg"), [])
        for bad in (b"<svg><script>1</script></svg>", b'<svg onload="x()"></svg>', b'<svg><image href="https://x/y.png"/></svg>',
                    b'<!DOCTYPE svg><svg/>', b'<svg><rect style="fill:url(https://x)"/></svg>', b"hello"):
            self.assertTrue(community.icon_problems(bad, ".svg"), bad)
        self.assertTrue(community.icon_problems(b"GIF89a", ".png"))
        self.assertTrue(community.icon_problems(b"<svg/>", ".exe"))

    def test_the_projects_own_submissions_and_icons_are_valid(self):
        folder = os.path.join(community.ROOT, "apps")
        self.assertEqual(len(community.load()), len([n for n in os.listdir(folder) if n.endswith(".json")]))
        for name in os.listdir(os.path.join(community.ROOT, "icons")):
            with open(os.path.join(community.ROOT, "icons", name), "rb") as f:
                self.assertEqual(community.icon_problems(f.read(), os.path.splitext(name)[1]), [], name)
        community.blocked()

    def test_blocked_projects_disappear(self):
        with mock.patch.object(community, "blocked", lambda *a: {"bad/app"}):
            cat = polish.apply({"apps": [{"id": i, "name": "x", "desc": "", "category": "Games"} for i in ("Bad/App", "ok/app")]})
            raw = {"nameWithOwner": "Bad/App", "isArchived": False}
            self.assertEqual(scan.build([raw], {}, 0), [])
        self.assertEqual([a["id"] for a in cat["apps"]], ["ok/app"])

    def test_contribute_buttons_wait_for_a_project_address(self):
        store, opened = gui.Store(), []
        with mock.patch.object(system, "open_external", opened.append):
            with mock.patch.object(config, "PROJECT_URL", ""):
                self.assertFalse(store.open_link("contribute", "add")["ok"])
            with mock.patch.object(config, "PROJECT_URL", "https://github.com/me/appimage-vault"):
                self.assertTrue(store.open_link("contribute", "add")["ok"])
                self.assertFalse(store.open_link("contribute", "nope")["ok"])
        self.assertEqual(opened, ["https://github.com/me/appimage-vault/blob/HEAD/CONTRIBUTING.md#add-your-app"])

    def test_report_and_support_open_the_right_pages(self):
        store, opened = gui.Store(), []
        store.catalog = {"generated": 1, "apps": [{"id": "me/tool", "release_url": "", "homepage": None}]}
        with mock.patch.object(system, "open_external", opened.append):
            self.assertTrue(store.open_link("me/tool", "report")["ok"])
            self.assertTrue(store.open_link("about", "support")["ok"])
            with mock.patch.object(config, "SUPPORT_URL", ""):
                self.assertFalse(store.open_link("about", "support")["ok"])
        self.assertEqual(opened, [config.REPORT_URL + "?template=report-listing.yml&title=Listing+report%3A+me%2Ftool&repo=me%2Ftool",
                                  config.SUPPORT_URL])


class PublishedList(unittest.TestCase):
    def setUp(self):
        self.store = gui.Store()
        self.store.catalog = {"generated": 100, "checked": 1, "apps": [], "fetched": 0}
        run_now = mock.Mock(side_effect=lambda target, daemon: mock.Mock(start=target))
        for patch in (mock.patch.object(gui.threading, "Thread", run_now), mock.patch.object(library, "save_catalog")):
            self.addCleanup(patch.stop)
            patch.start()

    def fetch(self, **kw):
        return mock.patch.object(gui.remote, "fetch", **kw)

    def test_opening_the_store_downloads_at_most_once_a_day(self):
        with self.fetch(return_value={"generated": 200, "checked": 1, "apps": []}) as fetch:
            self.store.refresh_if_old()
            self.store.refresh_if_old()
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual(self.store.catalog["generated"], 200)

    def test_an_older_published_list_is_not_used(self):
        with self.fetch(return_value={"generated": 50, "checked": 1, "apps": []}):
            self.store.start_refresh()
        self.assertEqual(self.store.catalog["generated"], 100)
        self.assertFalse(self.store.refresh["running"])
        self.assertIn("already", self.store.refresh["message"])

    def test_only_a_requested_refresh_reports_errors(self):
        with self.fetch(side_effect=OSError("offline")):
            self.store.refresh_if_old()
            self.assertEqual(self.store.refresh, {"running": False, "message": "", "error": False})
            self.store.start_refresh()
        self.assertEqual((self.store.refresh["running"], self.store.refresh["error"]), (False, True))


if __name__ == "__main__":
    unittest.main()
