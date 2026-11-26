# Runs in a clean container: install the package with the system's own tool, start the store, remove it.
# /pkg holds the packages (read-only).
set -e
. /etc/os-release; echo "== $PRETTY_NAME"
quiet() { "$@" >/tmp/step.log 2>&1 || { echo "FAILED: $*"; tail -20 /tmp/step.log; exit 1; }; }
if command -v apt-get >/dev/null; then
    export DEBIAN_FRONTEND=noninteractive
    quiet apt-get update
    quiet apt-get install -y /pkg/appimage-vault_*_all.deb
    REMOVE="apt-get remove -y appimage-vault"
    EXTRA="apt-get install -y --no-install-recommends desktop-file-utils fonts-dejavu-core"
elif command -v dnf >/dev/null; then
    quiet dnf install -y /pkg/appimage-vault-*.noarch.rpm
    REMOVE="dnf remove -y appimage-vault"
    EXTRA="dnf install -y desktop-file-utils dejavu-sans-fonts"
else
    quiet pacman -Syu --noconfirm
    quiet pacman -U --noconfirm /pkg/appimage-vault-*-any.pkg.tar.zst
    REMOVE="pacman -R --noconfirm appimage-vault"
    EXTRA="pacman -S --noconfirm --needed desktop-file-utils ttf-dejavu"
fi
echo "installed"
quiet $EXTRA
quiet desktop-file-validate /usr/share/applications/io.github.metalmike17.AppImageVault.desktop
echo "menu entry valid"
mkdir -p /tmp/home
if HOME=/tmp/home QT_QPA_PLATFORM=offscreen QTWEBENGINE_DISABLE_SANDBOX=1 QTWEBENGINE_CHROMIUM_FLAGS=--disable-gpu timeout 150 appimagevault --self-test </dev/null >/tmp/st.log 2>&1; then
    grep self-test /tmp/st.log
else
    echo "SELF-TEST FAILED"; tail -20 /tmp/st.log; exit 1
fi
quiet $REMOVE
test ! -e /usr/bin/appimagevault && test ! -e /usr/share/appimagevault && echo "removed cleanly" || { echo "LEFTOVERS"; exit 1; }
echo "PASS"
