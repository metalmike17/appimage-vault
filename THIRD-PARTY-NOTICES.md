# Third-party notices

AppImage Vault's own code is Copyright (C) 2026 metalmike17, under the GNU General Public License
version 3 (`GPL-3.0-only`). See [LICENSE](LICENSE). Everything below belongs to its own authors and keeps
its own license. This list is a good-faith record, not legal advice, and it has not had a legal review.

## The source code on GitHub

The repository does not include copies of the libraries below. You install Python and PySide6 yourself.
It does include license texts in `packaging/licenses/`, collected for use in the AppImage.

## The AppImage download

The AppImage is a ready-to-run package, so it carries other software with it. The matching license files
are inside it, under `usr/share/licenses/appimagevault/`. To read them:

    ./AppImage-Vault-x86_64.AppImage --appimage-extract 'usr/share/licenses/*'

`third-party/COMPONENTS.md` in that folder lists each package and exact version in that build.

| Component | License (summary) | Source code |
|---|---|---|
| Qt 6.8.3 libraries | LGPL-3.0 or GPL, with some add-ons GPL-3.0 only | <https://download.qt.io/archive/qt/6.8/6.8.3/> |
| Qt WebEngine, including Chromium | LGPL-3.0 or GPL for Qt's part; many licenses for Chromium and other parts | <https://download.qt.io/archive/qt/6.8/6.8.3/submodules/> |
| PySide6 and Shiboken6 6.8 | LGPL-3.0 or GPL | <https://download.qt.io/official_releases/QtForPython/> |
| CPython 3.10 | Python Software Foundation License | Ubuntu source links in `COMPONENTS.md` |
| System libraries from Ubuntu 22.04 | Various; see each package's copyright file | Ubuntu source links in `COMPONENTS.md` |
| PyInstaller startup code | GPL-2.0 or later, with an exception for packaged apps | <https://github.com/pyinstaller/pyinstaller> |
| AppImage type-2 runtime | MIT; includes musl (MIT), libfuse (LGPL-2.1), squashfuse (BSD), zstd (BSD), zlib and mimalloc (MIT) | <https://github.com/AppImage/type2-runtime> |

Some Qt add-ons in the bundle, such as Qt Charts, Qt Virtual Keyboard and Qt Quick 3D, are offered in
Qt's open-source edition under the GPL only. AppImage Vault does not use them directly.

`qt-6.8.3-licenses.txt.gz` (read it with `zcat`) holds the license files found in the official source
archives for these Qt modules: qt3d, qt5compat, qtbase, qtcharts, qtdatavis3d, qtdeclarative, qtgraphs,
qtimageformats, qtlocation, qtmultimedia, qtpositioning, qtquick3d, qtquicktimeline, qtremoteobjects,
qtscxml, qtsensors, qtserialport, qtshadertools, qtspeech, qtsvg, qtvirtualkeyboard, qtwayland,
qtwebchannel, qtwebengine, qtwebsockets and qtwebview. Each archive was checked against the fingerprint
Qt publishes. The file was not generated from each library's build record: it includes some parts that
are not in this build, and a license that appears only inside source code comments would not be in it.
Qt's own overview is at <https://doc.qt.io/qt-6.8/licenses-used-in-qt.html>.

### Replacing the libraries

The libraries are separate files. To use your own version of an LGPL library, extract the AppImage with
`--appimage-extract`, replace the file under `squashfs-root/usr/bin/_internal/`, and run
`squashfs-root/AppRun`.

### Source code

Copies of the corresponding source archives are attached to the same
[GitHub release](https://github.com/metalmike17/appimage-vault/releases) as the AppImage:

- AppImage Vault's own source, as the release's "Source code" download
- the Qt 6.8.3 module archives and the PySide6/Shiboken6 6.8.3 source
- the PyInstaller source for the version used
- the Ubuntu source packages for the versions listed in `COMPONENTS.md`
- the AppImage type-2 runtime source, build scripts and patch, with the libfuse and squashfuse source

The `.deb`, `.rpm` and Arch packages contain only AppImage Vault itself and use your system's Python and Qt.

The links in the table above point to the original publishers. If anything you need is missing, please open
an issue.

## The app list

- Names, descriptions, topics, star counts and release details come from public GitHub project pages.
- Some details and screenshot links come from the [AppImageHub feed](https://appimage.github.io/).
- Project names also come from [komi-store-backend-data](https://github.com/komi-store/komi-store-backend-data)
  (Apache-2.0) and from the [AM catalog](https://github.com/ivan-hc/AM) (GPL-3.0; project names only).
- App icons and screenshots are loaded from GitHub and AppImageHub while you browse. A few icons for the
  maintainer's own apps are included.
- The Epic Games Launcher entry links to Epic's own download and shows the picture of Epic's GitHub
  account. No Epic software is included.

Listed apps, their names, logos and screenshots belong to their owners and have their own licenses and
trademarks. Listing an app does not mean its owner endorses AppImage Vault.
