#!/bin/sh
# Copy the store into a package folder. Usage: sh stage.sh PROJECT_DIR DESTDIR LICENSE_DIR
set -eu
umask 022
SRC="$1"; OUT="$2"; LICENSES="$3"
ID=io.github.metalmike17.AppImageVault
mkdir -p "$OUT/usr/bin" "$OUT/usr/share/appimagevault" "$OUT/usr/share/applications" \
         "$OUT/usr/share/icons/hicolor/scalable/apps" "$OUT$LICENSES"
cp -r "$SRC/appimagevault" "$OUT/usr/share/appimagevault/"
find "$OUT/usr/share/appimagevault" -name __pycache__ -prune -exec rm -rf {} +
chmod -R u=rwX,go=rX "$OUT/usr/share/appimagevault"
install -m 755 "$SRC/packaging/native/appimagevault" "$OUT/usr/bin/appimagevault"
install -m 644 "$SRC/packaging/native/$ID.desktop" "$OUT/usr/share/applications/$ID.desktop"
install -m 644 "$SRC/appimagevault/data/appimagevault.svg" "$OUT/usr/share/icons/hicolor/scalable/apps/$ID.svg"
install -m 644 "$SRC/LICENSE" "$OUT$LICENSES/LICENSE"
