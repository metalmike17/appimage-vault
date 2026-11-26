#!/bin/sh
# Install AppImage Vault for the current user (no root). Run again to update.
#   sh install.sh              install
#   sh install.sh --uninstall  remove the store; installed AppImages are kept
set -eu
SRC="$(cd "$(dirname "$0")" && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CODE="$DATA/appimagevault"
BIN="$HOME/.local/bin/appimagevault"
DESKTOP="$DATA/applications/io.github.metalmike17.AppImageVault.desktop"

if [ "${1:-}" = "--uninstall" ]; then
    rm -rf "$CODE/appimagevault"
    rmdir "$CODE" 2>/dev/null || true
    rm -f "$BIN" "$DESKTOP"
    echo "AppImage Vault removed. Your AppImages and install records were kept."
    exit 0
fi

[ -f "$SRC/appimagevault/data/catalog.json" ] || { echo "No catalog yet: run the scan first."; exit 1; }
mkdir -p "$CODE" "$HOME/.local/bin" "$DATA/applications"
rm -rf "$CODE/appimagevault"
cp -r "$SRC/appimagevault" "$CODE/appimagevault"
find "$CODE/appimagevault" -name __pycache__ -prune -exec rm -rf {} +

cat > "$BIN" <<LAUNCH
#!/bin/sh
PYTHONPATH="$CODE\${PYTHONPATH:+:\$PYTHONPATH}" exec python3 -m appimagevault "\$@"
LAUNCH
chmod 755 "$BIN"

cat > "$DESKTOP" <<ENTRY
[Desktop Entry]
Type=Application
Name=AppImage Vault
GenericName=AppImage Store
Comment=Find, install and update AppImages from GitHub
Exec="$BIN"
Icon=$CODE/appimagevault/data/appimagevault.svg
Terminal=false
Categories=System;PackageManager;
Keywords=appimage;store;github;
StartupWMClass=io.github.metalmike17.AppImageVault
ENTRY
command -v kbuildsycoca6 >/dev/null && kbuildsycoca6 >/dev/null 2>&1 || true
echo "AppImage Vault installed. Open it from your app menu or run: appimagevault"
