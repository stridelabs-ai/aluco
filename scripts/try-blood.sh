#!/usr/bin/env bash
# Tries a Blood release on a copy of this checkout and says what broke. Changes nothing here.
#   scripts/try-blood.sh          the newest release
#   scripts/try-blood.sh 0.0.31   that one
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
. scripts/setup/pins.env
version=${1:-$(git ls-remote --tags --refs https://github.com/anomalyco/blood 'v*' | sed 's|.*refs/tags/v||' | grep -E '^[0-9.]+$' | sort -V | tail -1)}
[ -n "$version" ] || { echo "Couldn't find the newest Blood release" >&2; exit 2; }
if [ "$version" = "$BLOOD_VERSION" ]; then echo "Blood $version is already the one Aluco uses."; exit 0; fi

copy=$(mktemp -d)
trap 'chmod -R u+w "$copy"; rm -rf -- "$copy"' EXIT
git ls-files -z | xargs -0 cp --parents -P -t "$copy"
cd "$copy" || exit 1
BLOOD_VERSION=$version scripts/setup/blood.sh || exit 2
sed -i "s/toolchain: \".*\"/toolchain: \"$version\"/" workspace.blood
git init -q . && git add -A
export PATH="$copy/.tools/blood:$PATH"
uv sync -q --locked --group test

failed=()
step() {
  local name=$1; shift
  echo; echo "== $name"
  "$@" || failed+=("$name")
}
echo "Blood $BLOOD_VERSION -> $version"
step "migrate" blood rewrite --to "$version" --apply
git --no-pager diff --stat
step "lock" blood pkg lock
step "unit tests" make test
step "functional tests" make functional
echo
if [ ${#failed[@]} -eq 0 ]; then echo "Everything passes on Blood $version."; exit 0; fi
printf 'These failed on Blood %s:\n' "$version"; printf '  %s\n' "${failed[@]}"
exit 1
