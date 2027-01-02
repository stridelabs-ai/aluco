#!/usr/bin/env bash
# Makes the .deb and the Arch package from a staged tree:
#   scripts/package/packages.sh VERSION STAGE OUT
set -euo pipefail
# Everyone has to be able to read what gets packed, whatever the umask of the shell this runs in.
umask 022
version=$1 stage=$(realpath "$2") out=$3
cd "$(dirname "$0")/../.."
mkdir -p "$out"
case "$(uname -m)" in x86_64) deb=amd64 ;; aarch64) deb=arm64 ;; esac
tree=build/package-root
rm -rf "$tree" && mkdir -p "$tree"
trap 'rm -rf build/package-root' EXIT
cp -a "$stage/." "$tree/"
# The package manager updates this copy, not the script.
rm "$tree/share/aluco/install.sh"
export ALUCO_VERSION=$version ALUCO_ARCH=$deb
nfpm package -f packaging/nfpm.yaml -p deb -t "$out/aluco_${version}_$deb.deb"
nfpm package -f packaging/nfpm.yaml -p archlinux -t "$out/aluco-$version-1-$(uname -m).pkg.tar.zst"
