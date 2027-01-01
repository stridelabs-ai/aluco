#!/usr/bin/env bash
# Sets the version everywhere it's written. The release skill runs this before it tags.
#   scripts/release/update-version.sh 0.2.0
set -euo pipefail
version=${1:?usage: update-version.sh X.Y.Z}
version=${version#v}
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.]+)?$ ]] || { echo "$version isn't a version" >&2; exit 1; }
cd "$(dirname "$0")/../.."
sed -i "s/^pub const VERSION: str = \".*\"$/pub const VERSION: str = \"$version\"/" core/version.blood
grep -q "\"$version\"" core/version.blood
