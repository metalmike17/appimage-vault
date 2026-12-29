#!/bin/sh
# Add the desktop entry and update information, then turn an AppDir into an AppImage and its .zsync file.
# Usage: sh pack.sh APPDIR VERSION_FILE APPIMAGETOOL OUT_DIR      (needs zsyncmake)
set -eu
APPDIR="$1"; VERSION_FILE="$2"; TOOL="$3"; OUT="$4"
OWNER=metalmike17; REPO=appimage-vault; NAME=AppImage-Vault-x86_64.AppImage
VERSION="$(sed -n 's/^__version__ = "\([0-9][0-9A-Za-z.+-]*\)"$/\1/p' "$VERSION_FILE")"
[ -n "$VERSION" ] || { echo "pack.sh: no version in $VERSION_FILE" >&2; exit 1; }
cat > "$APPDIR/io.github.metalmike17.AppImageVault.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=AppImage Vault
Comment=Find, install and update AppImages from GitHub
Exec=appimagevault
Icon=appimagevault
Terminal=false
Categories=System;PackageManager;
X-AppImage-Name=AppImage Vault
X-AppImage-Version=$VERSION
X-AppImage-Arch=x86_64
X-AppImage-Homepage=https://github.com/$OWNER/$REPO
X-AppImage-UpdateURL=https://github.com/$OWNER/$REPO
EOF
# "latest" follows GitHub's latest release, which never includes pre-releases.
UPDATE="gh-releases-zsync|$OWNER|$REPO|latest|$NAME.zsync"
chmod -R a+rX "$APPDIR"      # everyone must be able to read an AppImage's files
cd "$OUT"      # appimagetool leaves the .zsync file in the current folder
rm -f "$NAME" "$NAME.zsync"
ARCH=x86_64 VERSION="$VERSION" "$TOOL" --appimage-extract-and-run --no-appstream -u "$UPDATE" "$APPDIR" "$OUT/$NAME"
[ -s "$NAME.zsync" ] || { echo "pack.sh: the .zsync file was not made (is zsyncmake installed?)" >&2; exit 1; }
chmod 755 "$NAME"
