#!/bin/sh
# Build dist/AppImage-Vault-x86_64.AppImage in an Ubuntu 22.04 container (needs podman).
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TOOLS="${XDG_CACHE_HOME:-$HOME/.cache}/appimagevault-build"
mkdir -p "$TOOLS" "$ROOT/dist"
# appimagetool is downloaded with AppImage Vault's own checks (GitHub fingerprint)
[ -x "$TOOLS/appimagetool.AppImage" ] || PYTHONPATH="$ROOT" python3 "$ROOT/packaging/get_appimagetool.py" "$TOOLS"
podman run --rm --security-opt label=disable -v "$ROOT:/src:ro" -v "$ROOT/dist:/out" -v "$TOOLS:/tools:ro" \
  docker.io/library/ubuntu:22.04 sh /src/packaging/inside-container.sh
ls -l "$ROOT/dist"
