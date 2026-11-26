Name:           appimage-vault
Version:        %{app_version}
Release:        1
Summary:        Find, install and update AppImages from GitHub
License:        GPL-3.0-only
URL:            https://github.com/metalmike17/appimage-vault
BuildArch:      noarch
Requires:       python3 >= 3.10
Requires:       python3-pyside6
Requires:       ca-certificates
Requires:       xdg-utils
%global debug_package %{nil}
%global __brp_python_bytecompile %{nil}

%description
A desktop store for AppImages published on GitHub. Early beta.
Listed apps are not safety-reviewed.

%install
sh /src/packaging/native/stage.sh /src %{buildroot} /usr/share/licenses/appimage-vault

%files
/usr/bin/appimagevault
/usr/share/appimagevault
/usr/share/applications/io.github.metalmike17.AppImageVault.desktop
/usr/share/icons/hicolor/scalable/apps/io.github.metalmike17.AppImageVault.svg
%license /usr/share/licenses/appimage-vault/LICENSE
