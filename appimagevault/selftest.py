"""Start the real window offscreen and check that the store loads. Used to test packaged builds."""
import os
import sys
import threading

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def online():
    """Can this build make a verified secure connection? Packaged builds often fail here."""
    import urllib.request
    try:
        with urllib.request.urlopen(urllib.request.Request("https://api.github.com/zen", headers={"User-Agent": "appimagevault"}), timeout=20):
            return True
    except Exception as e:
        print("self-test: secure connection failed:", e)
        return False


def run():
    from PySide6.QtCore import QTimer, QUrl
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWidgets import QApplication

    from . import gui
    srv = gui.make_server(gui.Store(), "selftest")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    app = QApplication(sys.argv[:1])
    view = QWebEngineView()
    view.resize(1200, 800)
    view.setUrl(QUrl(f"http://127.0.0.1:{srv.server_port}/?t=selftest"))
    view.show()
    result = {"cards": 0}

    def check():
        def done(count):
            result["cards"] = count or 0
            app.quit()
        view.page().runJavaScript("document.querySelectorAll('.card').length", done)

    QTimer.singleShot(8000, check)
    QTimer.singleShot(40000, app.quit)
    app.exec()
    srv.shutdown()
    print(f"self-test: {result['cards']} app cards shown")
    secure = online()
    print(f"self-test: secure connection {'works' if secure else 'FAILED'}")
    return 0 if result["cards"] and secure else 1
