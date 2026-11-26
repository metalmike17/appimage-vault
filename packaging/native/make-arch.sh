# Runs in an Arch Linux container. /src is the project (read-only), /out receives the package.
set -eu
pacman -Sy --noconfirm --needed fakeroot debugedit binutils >/dev/null 2>&1
useradd -m builder
mkdir /tmp/arch && sed "s/@VERSION@/$1/" /src/packaging/native/PKGBUILD > /tmp/arch/PKGBUILD
chown -R builder /tmp/arch
cd /tmp/arch
su builder -c "PACKAGER='metalmike17 <279931059+metalmike17@users.noreply.github.com>' PKGEXT=.pkg.tar.zst makepkg --nodeps --noconfirm" >/tmp/arch.log 2>&1 || { tail -20 /tmp/arch.log; exit 1; }
cp /tmp/arch/*.pkg.tar.zst /out/
