#!/usr/bin/env bash
# Installs the pinned Blood compiler into .tools/blood in this checkout, or into $1. Needs no
# password. Set BLOOD_VERSION to try another release: its checksum then comes from the release
# itself, because nobody has pinned it yet.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
asked=${BLOOD_VERSION:-}
# shellcheck source=pins.env
. "$here/pins.env"
pinned=$BLOOD_VERSION
[ -n "$asked" ] && BLOOD_VERSION=$asked
dest=${1:-$here/../../.tools/blood}

case "$(uname -m)" in
  x86_64) host=linux-x86_64 sum=$BLOOD_SHA256_X86_64 ;;
  aarch64) host=linux-arm64 sum=$BLOOD_SHA256_ARM64 ;;
  *) echo "Blood has no build for $(uname -m)" >&2; exit 1 ;;
esac

if [ -x "$dest/blood" ] && [ "$("$dest/blood" --version | awk '{print $2}')" = "$BLOOD_VERSION" ]; then
  echo "Blood $BLOOD_VERSION is already in $dest"
  exit 0
fi

archive=blood-$BLOOD_VERSION-$host.tar.gz
base=https://github.com/anomalyco/blood/releases/download/v$BLOOD_VERSION
tmp=$(mktemp -d)
trap 'chmod -R u+w "$tmp"; rm -rf -- "$tmp"' EXIT
curl -fsSL --retry 3 "$base/$archive" -o "$tmp/$archive"
if [ "$BLOOD_VERSION" != "$pinned" ]; then
  sum=$(curl -fsSL --retry 3 "$base/SHA256SUMS.txt" | awk -v f="$archive" '$2 == f {print $1}')
fi
echo "$sum  $tmp/$archive" | sha256sum -c --quiet -
mkdir "$tmp/new"
tar -xzf "$tmp/$archive" -C "$tmp/new"
mkdir -p "$(dirname "$dest")"
if [ -e "$dest" ]; then chmod -R u+w "$dest"; rm -rf -- "$dest"; fi
mv "$tmp/new" "$dest"
echo "Blood $BLOOD_VERSION is in $dest"
