#!/bin/sh
# Runs inside ubuntu:22.04. /src is the project (read-only), /out receives the AppImage,
# /tools holds appimagetool.
set -eu
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends python3 python3-venv python3-pip libpython3.10 binutils file desktop-file-utils ca-certificates curl squashfs-tools zsync libatomic1 \
  libgl1 libegl1 libglib2.0-0 libfontconfig1 libfreetype6 libdbus-1-3 libnss3 libnspr4 libasound2 libxkbcommon0 libxkbcommon-x11-0 libxkbfile1 \
  libx11-xcb1 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 \
  libxcomposite1 libxdamage1 libxrandr2 libxtst6 libxi6 libsm6 libice6 libwayland-client0 libwayland-cursor0 libwayland-egl1 >/dev/null
python3 -m venv /tmp/venv
/tmp/venv/bin/pip install -q "PySide6==6.8.3" "pyinstaller==6.*"
cp -r /src/appimagevault /tmp/appimagevault
find /tmp/appimagevault -name __pycache__ -prune -exec rm -rf {} +
printf 'import appimagevault.__main__  # a plain import, so the packager can see what the app needs\n' > /tmp/start.py
cd /tmp
/tmp/venv/bin/pyinstaller --noconfirm --log-level WARN --windowed --name appimagevault --paths /tmp \
  --collect-submodules appimagevault --add-data /tmp/appimagevault/data:appimagevault/data start.py
APPDIR=/tmp/AppImageVault.AppDir
mkdir -p $APPDIR/usr/bin
cp -r /tmp/dist/appimagevault/. $APPDIR/usr/bin/
# These must come from the computer running the store: older bundled copies clash with its graphics drivers.
for lib in libgbm.so libwayland-client.so libwayland-cursor.so libwayland-egl.so libwayland-server.so libdrm.so \
           libstdc++.so libgcc_s.so libfontconfig.so libfreetype.so; do
  find $APPDIR/usr/bin/_internal -maxdepth 1 -name "$lib*" -delete
done
# AppRun uses our libexpat only where the system's is older. Stop if its check no longer fits our Python.
mkdir -p $APPDIR/usr/lib/fallback
mv $APPDIR/usr/bin/_internal/libexpat.so.1 $APPDIR/usr/lib/fallback/
NEEDED="$(sed -n 's/^NEEDED=\([A-Za-z0-9_]*\).*/\1/p' /src/packaging/AppRun)"
grep -q "$NEEDED" $APPDIR/usr/lib/fallback/libexpat.so.1
grep -q "$NEEDED" $APPDIR/usr/bin/_internal/libpython3.10.so.1.0
cp /tmp/appimagevault/data/appimagevault.svg $APPDIR/appimagevault.svg
mkdir -p $APPDIR/usr/share/licenses/appimagevault
cp /src/LICENSE /src/THIRD-PARTY-NOTICES.md $APPDIR/usr/share/licenses/appimagevault/
apt-get install -y -qq --no-install-recommends musl >/dev/null  # only for its copyright file (the AppImage startup program uses musl)
python3 /src/packaging/collect_licenses.py $APPDIR /tmp/venv $APPDIR/usr/share/licenses/appimagevault/third-party
cp $APPDIR/usr/share/licenses/appimagevault/third-party/COMPONENTS.md /out/COMPONENTS.md
QT_QPA_PLATFORM=offscreen /tmp/venv/bin/python /src/packaging/make_icon.py /tmp/appimagevault/data/appimagevault.svg $APPDIR/.DirIcon
cp /src/packaging/AppRun $APPDIR/AppRun
chmod 755 $APPDIR/AppRun
sh /src/packaging/pack.sh $APPDIR /src/appimagevault/__init__.py /tools/appimagetool.AppImage /out
