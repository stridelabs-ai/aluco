#!/usr/bin/env bash
# Builds a release of Aluco and lays it out as it is installed, under DEST:
#   scripts/package/stage.sh VERSION DEST
# The archive, the .deb and the Arch package all hold this same tree.
set -euo pipefail
# Everyone has to be able to read what gets packed, whatever the umask of the shell this runs in.
umask 022
version=$1 dest=$2
cd "$(dirname "$0")/../.."
# shellcheck source=../setup/pins.env
. scripts/setup/pins.env
export BLOOD_CC=${BLOOD_CC:-clang-19}
# Blood builds for recent x86-64 chips unless it's told not to.
export BLOOD_CPU=generic

was=$(sed -n 's/^pub const VERSION: str = "\(.*\)"$/\1/p' core/version.blood)
trap 'scripts/release/update-version.sh "$was"' EXIT
scripts/release/update-version.sh "$version"

rm -rf "$dest"
mkdir -p "$dest"/{bin,lib/aluco,share/aluco/fonts,share/applications,share/doc/aluco}
blood build aluco_cli.main -o "$dest/bin/aluco" &
blood build aluco_window.main -o "$dest/bin/aluco-window"
wait %1
wgpu=$(ldd "$dest/bin/aluco-window" | sed -n 's/^\s*libwgpu_native.so => \(\/[^ ]*\).*/\1/p')
install -m 755 "$wgpu" "$dest/lib/aluco/libwgpu_native.so"
strip --strip-unneeded "$dest/lib/aluco/libwgpu_native.so" "$dest/bin/aluco" "$dest/bin/aluco-window"
# shellcheck disable=SC2016
patchelf --set-rpath '$ORIGIN/../lib/aluco' "$dest/bin/aluco-window"

tmp=$(mktemp -d)
curl -fsSL --retry 3 -o "$tmp/inter.zip" "https://github.com/rsms/inter/releases/download/v$INTER_VERSION/Inter-$INTER_VERSION.zip"
echo "$INTER_SHA256  $tmp/inter.zip" | sha256sum -c --quiet -
python3 -m zipfile -e "$tmp/inter.zip" "$tmp/inter"
for w in Regular Medium SemiBold Bold; do install -m 644 "$tmp/inter/extras/ttf/Inter-$w.ttf" "$dest/share/aluco/fonts/"; done
install -m 644 "$tmp/inter/LICENSE.txt" "$dest/share/doc/aluco/Inter-LICENSE.txt"
rm -rf "$tmp"

install -m 755 install.sh "$dest/share/aluco/install.sh"
install -m 644 packaging/aluco.desktop "$dest/share/applications/"
install -Dm 644 packaging/icons/aluco.svg "$dest/share/icons/hicolor/scalable/apps/aluco.svg"
for s in 48 128 256; do install -Dm 644 "packaging/icons/aluco-$s.png" "$dest/share/icons/hicolor/${s}x$s/apps/aluco.png"; done
install -m 644 LICENSE "$dest/share/doc/aluco/LICENSE"
install -m 644 packaging/{THIRD_PARTY.md,Blood-LICENSE.txt,wgpu-native-LICENSE.txt} "$dest/share/doc/aluco/"
"$dest/bin/aluco" --version
