"""Point AppImage Vault at a temporary home. Every test file must import this before importing appimagevault."""
import os
import sys
import tempfile

assert "appimagevault.library" not in sys.modules, "appimagevault was imported before the tests were isolated"
TMP = tempfile.mkdtemp(prefix="appimagevault-test-")
HOME = os.path.join(TMP, "home")
os.environ.update(HOME=HOME, APPIMAGEVAULT_APPS=os.path.join(TMP, "App Images"),
                  XDG_DATA_HOME=os.path.join(TMP, "data"), XDG_CONFIG_HOME=os.path.join(TMP, "config"),
                  XDG_CACHE_HOME=os.path.join(TMP, "cache"))

from appimagevault import library  # noqa: E402

for folder in (library.HOME, library.APPS_DIR, library.STATE_DIR, library.MENU_DIR, library.ICON_DIR,
               library.downloads_dir()):
    # stop before any test runs if one of these still points at a real folder
    if not os.path.abspath(folder).startswith(TMP + os.sep):
        raise RuntimeError(f"tests are not isolated: {folder}")
