# Runs in a Fedora container. /src is the project (read-only), /out receives the package.
set -eu
dnf install -y -q rpm-build >/dev/null
rpmbuild -bb --define "app_version $1" --define "_topdir /tmp/rpm" --define "dist %{nil}" /src/packaging/native/appimage-vault.spec >/tmp/rpm.log 2>&1 || { tail -20 /tmp/rpm.log; exit 1; }
cp /tmp/rpm/RPMS/noarch/*.rpm /out/
