"""Open the store in a native Qt WebEngine window, or the default browser without PySide6."""
import sys
import webbrowser

from . import system

APP_ID = "io.github.metalmike17.AppImageVault"


def open_in_browser(url):
    """Python's webbrowser would pass on our bundled libraries. They break KDE's link opener, and then
    Python tries other browsers instead of the default one."""
    if system.packaged():
        try:
            system.open_external(url)
            return
        except OSError:  # no xdg-open here
            pass
    webbrowser.open(url)


def show(url, icon, prefer="auto"):
    if prefer == "auto":
        try:
            from PySide6.QtWebEngineWidgets import QWebEngineView
            from PySide6.QtGui import QColor, QIcon
            from PySide6.QtWidgets import QApplication
            from PySide6.QtCore import QUrl
        except Exception as e:
            print(f"AppImage Vault: its own window can't open ({e}), so it opens in your browser.", file=sys.stderr)
        else:
            app = QApplication.instance() or QApplication(sys.argv[:1])
            app.setApplicationName("AppImage Vault")
            app.setDesktopFileName(APP_ID)
            view = QWebEngineView()
            view.setWindowTitle("AppImage Vault")
            view.setWindowIcon(QIcon(icon))
            view.resize(1500, 920)
            view.page().setBackgroundColor(QColor("#0F1218"))
            view.setUrl(QUrl(url))
            view.show()
            app.exec()
            return "qt"
    open_in_browser(url)
    return "browser"
