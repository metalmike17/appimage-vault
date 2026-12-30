"""Keep AppImage Vault working, and well behaved, when it runs from its own packaged AppImage."""
import os
import subprocess
import sys

PACKAGE_VARIABLES = ("APPDIR", "APPIMAGE", "ARGV0", "OWD", "PYTHONHOME", "PYTHONPATH", "QT_PLUGIN_PATH",
                     "QT_QPA_PLATFORM_PLUGIN_PATH", "QML2_IMPORT_PATH", "QML_IMPORT_PATH",
                     "QTWEBENGINEPROCESS_PATH", "QTWEBENGINE_RESOURCES_PATH", "QTWEBENGINE_LOCALES_PATH",
                     "PYSIDE6_OPTION_PYTHON_ENUM")
CERTIFICATES = ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt",
                "/etc/ssl/ca-bundle.pem", "/etc/ssl/cert.pem")


def packaged():
    return bool(getattr(sys, "frozen", False))


def clean_env(env=None):
    """The environment for other programs: without the libraries bundled inside our package."""
    env = dict(os.environ if env is None else env)
    if not packaged():
        return env
    original = env.pop("LD_LIBRARY_PATH_ORIG", None)
    env.pop("LD_LIBRARY_PATH", None)
    ours = env.get("APPDIR")  # AppRun may have added a folder from inside the package
    original = ":".join(p for p in (original or "").split(":") if p and not (ours and p.startswith(ours + "/")))
    if original:
        env["LD_LIBRARY_PATH"] = original
    for name in PACKAGE_VARIABLES + tuple(k for k in env if k.startswith("_PYI_")):
        env.pop(name, None)
    if env.pop("APPIMAGEVAULT_SET_CERT", None):
        env.pop("SSL_CERT_FILE", None)
    return env


def setup_certificates():
    """Distributions keep trusted certificates in different places; point Python at the one here."""
    import ssl
    if os.environ.get("SSL_CERT_FILE"):
        return
    default = ssl.get_default_verify_paths()
    if packaged() or not (default.cafile and os.path.exists(default.cafile)):
        for path in CERTIFICATES:
            if os.path.exists(path):
                os.environ["SSL_CERT_FILE"] = path
                os.environ["APPIMAGEVAULT_SET_CERT"] = "1"
                return


def open_external(target):
    """Open a web address or folder with the desktop's own tools."""
    subprocess.Popen(["xdg-open", target], env=clean_env(), start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
