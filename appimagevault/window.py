"""Open the store in a native Qt WebEngine window, or the default browser without PySide6."""
import sys
import webbrowser

APP_ID = "io.github.metalmike17.AppImageVault"


def show(url, icon, prefer="auto"):
    if prefer == "auto":
        try:
            from PySide6.QtWebEngineWidgets import QWebEngineView
            from PySide6.QtGui import QColor, QIcon
            from PySide6.QtWidgets import QApplication
            from PySide6.QtCore import QUrl
        except Exception:
            pass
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
    webbrowser.open(url)
    return "browser"
