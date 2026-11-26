#!/bin/sh
# Build the .deb, .rpm and Arch packages into dist/packages (needs podman).
set -eu
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
VERSION="$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$ROOT/appimagevault/__init__.py")"
OUT="$ROOT/dist/packages"
mkdir -p "$OUT"
run() { podman run --rm --security-opt label=disable -v "$ROOT:/src:ro" -v "$OUT:/out" "$1" sh "/src/packaging/native/$2" "$VERSION"; }
run docker.io/library/debian:trixie make-deb.sh
run registry.fedoraproject.org/fedora:44 make-rpm.sh
run docker.io/library/archlinux:latest make-arch.sh
ls -l "$OUT"
