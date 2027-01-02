#!/usr/bin/env bash
# Installs the pinned wgpu-native, which a Blood window draws with, into $1 (default /usr/local,
# where Blood looks). Only building the window needs it.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
# shellcheck source=pins.env
. "$here/pins.env"
dest=${1:-/usr/local}
case "$(uname -m)" in
  x86_64) arch=x86_64 sum=$WGPU_SHA256_X86_64 ;;
  aarch64) arch=aarch64 sum=$WGPU_SHA256_ARM64 ;;
  *) echo "wgpu-native has no build for $(uname -m)" >&2; exit 1 ;;
esac
as_root=()
# `install` rather than `mkdir`, because sudo keeps your umask: under 077 a new folder would be
# root's alone, and the compiler couldn't read what's in it.
[ -d "$dest/lib" ] || install -d -m 755 "$dest/lib" 2>/dev/null || true
[ -w "$dest/lib" ] || as_root=(sudo)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
curl -fsSL --retry 3 -o "$tmp/wgpu.zip" "https://github.com/gfx-rs/wgpu-native/releases/download/v$WGPU_VERSION/wgpu-linux-$arch-release.zip"
echo "$sum  $tmp/wgpu.zip" | sha256sum -c --quiet -
python3 -m zipfile -e "$tmp/wgpu.zip" "$tmp/out"
[ -d "$dest/lib" ] || "${as_root[@]}" install -d -m 755 "$dest/lib"
"${as_root[@]}" install -d -m 755 "$dest/include/webgpu"
"${as_root[@]}" install -m 644 "$tmp/out/include/webgpu/webgpu.h" "$tmp/out/include/webgpu/wgpu.h" "$dest/include/webgpu/"
"${as_root[@]}" install -m 755 "$tmp/out/lib/libwgpu_native.so" "$dest/lib/"
if [ "$dest" = /usr/local ]; then "${as_root[@]}" ldconfig; fi
echo "wgpu-native $WGPU_VERSION is in $dest"
