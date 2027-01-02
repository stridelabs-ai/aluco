#!/usr/bin/env bash
# Proves install.sh in home folders that aren't plain: a space in the path, a strict umask, a
# linked ~/.local, settings of your own for where data goes, an older aluco in the way, and runs
# that were cut off. Needs no container and no password, and writes only in a folder of its own.
#   scripts/package/try-odd-homes.sh DIR
# DIR holds install.sh and the archive.
set -euo pipefail
dir=$(realpath "$1")
top=$(mktemp -d "${ODD_HOMES_IN:-${TMPDIR:-/tmp}}/aluco-odd.XXXXXX")
trap 'rm -rf "$top"' EXIT
fail() { echo "FAILED: $*" >&2; exit 1; }
n=0
new_home() { n=$((n + 1)); h="$top/$n ${1:-}"; mkdir "$h"; extra=(); }
me() { (cd / && env -i HOME="$h" PATH="/usr/bin:/bin" ALUCO_ALLOW_ROOT=1 "${extra[@]}" "$@"); }
works() { me "$h/.local/bin/aluco" status | grep -q "No skills" || fail "$1: it doesn't run"; }
gone() {
  me "$h/.local/bin/aluco" uninstall --yes >/dev/null || fail "$1: uninstall"
  left=$(find "$h" \( -type f -o -type l \) -name '*aluco*' -not -path '*/state/*' -not -path '*/.cache/*')
  [ -z "$left" ] || fail "$1: left behind $left"
}

echo "== a space and an accent in the path"
new_home "dés k"; me sh "$dir/install.sh" >/dev/null; works "space"; gone "space"

echo "== a shell that lets nobody else read new files"
new_home; (umask 077; me sh "$dir/install.sh" >/dev/null); works "umask"; gone "umask"

echo "== ~/.local is a link, as with dotfiles"
new_home; mkdir "$h/dotfiles"; ln -s dotfiles "$h/.local"; me sh "$dir/install.sh" >/dev/null; works "link"; gone "link"
[ -L "$h/.local" ] || fail "link: ~/.local isn't a link any more"

echo "== data goes somewhere else"
new_home; extra=(XDG_DATA_HOME="$h/my data"); me sh "$dir/install.sh" >/dev/null; works "data"
[ -d "$h/my data/aluco/versions" ] || fail "data: it went elsewhere"; gone "data"

echo "== an aluco that another machine set up is replaced"
new_home; mkdir -p "$h/.local/bin"; printf '#!/bin/sh\necho old\n' > "$h/.local/bin/aluco"; chmod +x "$h/.local/bin/aluco"
me sh "$dir/install.sh" >/dev/null; works "older"; gone "older"

echo "== a system that lets nothing in /tmp run"
if unshare -rm true 2>/dev/null; then
  new_home
  me unshare -rm sh -c 'mount -t tmpfs -o noexec none /var/tmp && TMPDIR=/var/tmp exec sh "$1"' - "$dir/install.sh" >/dev/null || fail "noexec: it didn't install"
  works "noexec"; gone "noexec"
else echo "   left out: this system has no way to try it"; fi

echo "== a refused archive leaves nothing"
new_home; cp -r "$dir" "$top/bad"; for f in "$top"/bad/aluco-*.tar.gz; do printf x >> "$f"; done
me sh "$top/bad/install.sh" 2>/dev/null && fail "refused: it was taken"
[ -z "$(ls -A "$h")" ] || fail "refused: left $(ls -A "$h")"

echo "== cut off at any moment, then run again"
if command -v strace >/dev/null; then
  new_home; me sh "$dir/install.sh" >/dev/null; kept="$h"; cuts=0
  for first in empty installed; do
    # Each program the script starts is a moment to stop it at.
    for at in $(seq 1 80); do
      new_home; [ $first = empty ] || cp -a "$kept/.local" "$h/"
      me strace -qq -o /dev/null -e trace=clone,clone3,vfork -e "inject=clone,clone3,vfork:signal=KILL:when=$at" sh "$dir/install.sh" >/dev/null 2>&1 && break
      cuts=$((cuts + 1))
      me sh "$dir/install.sh" >/dev/null || fail "cut off at $at ($first): the next run failed"
      works "cut off at $at ($first)"
      left=$(find "$h/.local/share/aluco" -mindepth 1 -maxdepth 2 -name '.*')
      [ -z "$left" ] || fail "cut off at $at ($first): left $left"
      rm -rf "$h"
    done
  done
  [ $cuts -gt 20 ] || fail "only $cuts cuts"
  echo "   $cuts cuts"
else echo "   left out: needs strace"; fi
echo "ok"
