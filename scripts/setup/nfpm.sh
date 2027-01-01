#!/usr/bin/env bash
# Installs the pinned nfpm, which makes the packages, into $1 (default /usr/local/bin).
set -euo pipefail
. "$(dirname "$0")/pins.env"
dest=${1:-/usr/local/bin}
case "$(uname -m)" in x86_64) a=x86_64 ;; aarch64) a=arm64 ;; esac
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
base=https://github.com/goreleaser/nfpm/releases/download/v$NFPM_VERSION f=nfpm_${NFPM_VERSION}_Linux_$a.tar.gz
curl -fsSL --retry 3 -o "$tmp/$f" "$base/$f"
curl -fsSL --retry 3 -o "$tmp/checksums.txt" "$base/checksums.txt"
echo "$NFPM_CHECKSUMS_SHA256  $tmp/checksums.txt" | sha256sum -c --quiet -
(cd "$tmp" && grep " $f\$" checksums.txt | sha256sum -c --quiet - && tar -xzf "$f" nfpm)
if [ -w "$dest" ]; then install -m 755 "$tmp/nfpm" "$dest/"; else sudo install -m 755 "$tmp/nfpm" "$dest/"; fi
nfpm --version | head -3
