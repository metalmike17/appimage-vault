# Runs in a Debian container. /src is the project (read-only), /out receives the package.
set -eu
VERSION="$1"; ROOT=/tmp/pkg
sh /src/packaging/native/stage.sh /src $ROOT /usr/share/doc/appimage-vault
cat > $ROOT/usr/share/doc/appimage-vault/copyright <<'TXT'
AppImage Vault
Copyright (C) 2026 metalmike17
Source: https://github.com/metalmike17/appimage-vault
License: GPL-3.0-only. On Debian systems the text is in /usr/share/common-licenses/GPL-3.
TXT
mkdir $ROOT/DEBIAN
cat > $ROOT/DEBIAN/control <<TXT
Package: appimage-vault
Version: $VERSION-1
Architecture: all
Maintainer: metalmike17 <279931059+metalmike17@users.noreply.github.com>
Section: utils
Priority: optional
Depends: python3 (>= 3.10), python3-pyside6.qtcore, python3-pyside6.qtgui, python3-pyside6.qtwidgets, python3-pyside6.qtwebenginewidgets, ca-certificates, xdg-utils
Homepage: https://github.com/metalmike17/appimage-vault
Installed-Size: $(du -sk $ROOT/usr | cut -f1)
Description: find, install and update AppImages from GitHub
 A desktop store for AppImages published on GitHub. Early beta.
 Listed apps are not safety-reviewed.
TXT
dpkg-deb --root-owner-group --build $ROOT /out/appimage-vault_${VERSION}-1_all.deb
