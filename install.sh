#!/bin/sh
# Installs Aluco for you alone, without a password, and updates or removes it. `--help` says how.
#
# Each version has its own folder in ~/.local/share/aluco/versions. ~/.local/bin/aluco is a link
# that moves last, so a download that breaks off leaves the version you had.
#
# It also runs straight from the web, as `curl ... | sh`. A shell reads all of a { } before it starts
# on it, so a script that arrives cut short does nothing.
{
set -eu

repo=stridelabs-ai/aluco
data=${XDG_DATA_HOME:-"$HOME/.local/share"}
base=$data/aluco
bin=$HOME/.local/bin
from='' command_only='' action=install

say() { printf '%s\n' "$*"; }
stop() { printf '%s\n' "$*" >&2; exit 1; }
usage() {
  cat <<'END'
Installs Aluco for you alone, without a password, and updates or removes it.

  sh install.sh                  install, or update to the newest release
  sh install.sh --command-only   only the aluco command, without the window
  sh install.sh --from FILE      install this aluco-*.tar.gz instead of downloading one
  sh install.sh --back           go back to the version before this one
  sh install.sh --uninstall      remove it. Your skills and settings stay

Straight from the web, options go after `sh -s --`:

  curl -fsSL https://stridelabs-ai.github.io/aluco/install.sh | sh -s -- --command-only
END
}

while [ $# -gt 0 ]; do
  case "$1" in
    --command-only) command_only=1 ;;
    --from) [ $# -gt 1 ] || stop "--from needs a file"; from=$2; shift ;;
    --back) action=back ;;
    --uninstall) action=uninstall ;;
    -h|--help) usage; exit 0 ;;
    *) stop "install.sh doesn't know $1. Try --help" ;;
  esac
  shift
done

[ "$(uname -s)" = Linux ] || stop "Aluco runs on Linux for now."
if [ "$(id -u)" = 0 ] && [ -z "${ALUCO_ALLOW_ROOT:-}" ]; then
  stop "Run this as yourself, without sudo. It only writes in your home folder."
fi

# The version in use, or nothing when its folder isn't whole, as after a run that was cut off.
version_now() { [ -x "$base/current/bin/aluco" ] && basename "$(readlink "$base/current")" || true; }

# Points a link at $1 in one step, so there's never a moment without it.
point() {
  ln -s "$1" "$2.new.$$"
  mv -Tf "$2.new.$$" "$2"
}

# The command's own link, and the menu entry when the window is there.
link_up() {
  mkdir -p "$bin"
  point "$base/current/bin/aluco" "$bin/aluco"
  apps=$data/applications
  if [ -x "$base/current/bin/aluco-window" ]; then
    mkdir -p "$apps"
    sed "s|^Exec=aluco |Exec=\"$bin/aluco\" |" "$base/current/share/applications/aluco.desktop" > "$apps/aluco.desktop.new"
    mv -f "$apps/aluco.desktop.new" "$apps/aluco.desktop"
    (cd "$base/current/share/icons" && find hicolor -type f) | while read -r icon; do
      mkdir -p "$data/icons/$(dirname "$icon")"
      cp -f "$base/current/share/icons/$icon" "$data/icons/$icon"
    done
  else
    drop_menu
  fi
}

drop_menu() {
  rm -f "$data/applications/aluco.desktop"
  for icon in "$data"/icons/hicolor/*/apps/aluco.png "$data"/icons/hicolor/scalable/apps/aluco.svg; do rm -f "$icon"; done
}

if [ "$action" = uninstall ]; then
  [ -d "$base/versions" ] || stop "Aluco isn't installed here by this script."
  case "$(readlink "$bin/aluco" 2>/dev/null || true)" in "$base"/*) rm -f "$bin/aluco" ;; esac
  drop_menu
  rm -rf "$base"
  say "Aluco is removed. Your skills and your agents' settings are as they were."
  state=${XDG_STATE_HOME:-"$HOME/.local/state"}/aluco
  if [ -d "$state" ]; then
    say "Saved copies for undo, and Aluco's own notes, are still in $state."
    say "Its settings are in ${XDG_CONFIG_HOME:-"$HOME/.config"}/aluco. Delete both if you don't want them."
  fi
  exit 0
fi

if [ "$action" = back ]; then
  now=$(version_now)
  [ -L "$base/previous" ] || stop "There's no version to go back to."
  before=$(basename "$(readlink "$base/previous")")
  [ -d "$base/versions/$before" ] || stop "There's no version to go back to."
  point "versions/$before" "$base/current"
  point "versions/$now" "$base/previous"
  link_up
  say "Aluco is back to $before. Run this again for $now."
  exit 0
fi

# A package and this script would each update their own copy, and you'd never know which one runs.
if command -v dpkg-query >/dev/null && dpkg-query -W -f '${Status}' aluco 2>/dev/null | grep -q 'install ok'; then
  stop "Aluco is already installed as an apt package. Update it with apt, or remove it first: sudo apt remove aluco"
fi
if command -v pacman >/dev/null && pacman -Q aluco >/dev/null 2>&1; then
  stop "Aluco is already installed as a pacman package. Update it with pacman, or remove it first: sudo pacman -R aluco"
fi

case "$(uname -m)" in
  x86_64|amd64) arch=x86_64 ;;
  aarch64|arm64) arch=aarch64 ;;
  *) stop "There's no Aluco for $(uname -m) yet, only for x86-64 and arm64." ;;
esac

# In the home folder, because some systems let nothing in /tmp run, and the new version is started
# once before it's installed.
mkdir -p "$base"
rm -rf "$base"/.work.*
work=$(mktemp -d "$base/.work.XXXXXX")
tidy() {
  rm -rf "$work"
  # Nothing was installed, so nothing stays, not even a folder.
  rmdir "$base" "$data" 2>/dev/null && [ "$data" = "$HOME/.local/share" ] && rmdir "$HOME/.local" 2>/dev/null || true
}
trap tidy EXIT
trap 'exit 1' INT TERM

# A test build comes as a folder with this script and one archive in it.
if [ -z "$from" ] && [ -f "$0" ]; then
  for f in "$(dirname "$0")"/aluco-*-linux-"$arch".tar.gz; do [ -f "$f" ] && from=$f; done
fi
if [ -n "$from" ]; then
  [ -f "$from" ] || stop "There's no file $from"
  [ -f "$from.sha256" ] || stop "$from.sha256 should be beside it, and isn't. Without it the archive can't be checked."
  cp "$from" "$work/aluco.tar.gz"
  sum=$(cut -d ' ' -f 1 "$from.sha256")
else
  command -v curl >/dev/null || stop "This needs curl to download Aluco."
  latest=$(curl -fsSLo /dev/null -w '%{url_effective}' "https://github.com/$repo/releases/latest" 2>/dev/null || true)
  tag=${latest##*/}
  case "$tag" in v[0-9]*) ;; *) stop "Aluco has no release to download yet." ;; esac
  if [ "$(version_now)" = "${tag#v}" ]; then say "Aluco ${tag#v} is the newest, and you have it."; exit 0; fi
  name=aluco-${tag#v}-linux-$arch.tar.gz
  say "Downloading Aluco ${tag#v}"
  curl -fsSL --retry 3 -o "$work/aluco.tar.gz" "https://github.com/$repo/releases/download/$tag/$name" || stop "$name couldn't be downloaded. Nothing changed."
  sum=$(curl -fsSL --retry 3 "https://github.com/$repo/releases/download/$tag/$name.sha256" | cut -d ' ' -f 1) || stop "Its checksum couldn't be downloaded. Nothing changed."
fi
[ "$(sha256sum "$work/aluco.tar.gz" | cut -d ' ' -f 1)" = "$sum" ] || stop "The archive doesn't match its checksum, so it wasn't installed."

mkdir "$work/out"
tar -xzf "$work/aluco.tar.gz" -C "$work/out" --strip-components 1
new=$("$work/out/bin/aluco" --version 2>/dev/null | cut -d ' ' -f 2) || true
[ -n "$new" ] || stop "Aluco doesn't start on this system. It needs Ubuntu 24.04 or something as new (glibc 2.39). Nothing changed."

# The window needs libraries that a desktop already has. Where one is missing, the command is
# still worth having.
missing=''
if [ -z "$command_only" ]; then
  missing=$(ldd "$work/out/bin/aluco-window" 2>/dev/null | sed -n 's/^[[:space:]]*\([^ ]*\) => not found.*/\1/p')
  # The graphics library loads this one by itself.
  PATH="$PATH:/usr/sbin:/sbin" ldconfig -p 2>/dev/null | grep -q 'libvulkan\.so\.1' || missing="$missing libvulkan.so.1"
  if [ -n "$(printf %s "$missing" | tr -d ' \n')" ]; then
    command_only=1
    pkgs=''
    for lib in $missing; do
      if command -v pacman >/dev/null; then
        case "$lib" in
          libvulkan*) p=vulkan-icd-loader ;; libwayland*) p=wayland ;; libxkbcommon*) p=libxkbcommon ;; libxcb*) p=libxcb ;;
          libharfbuzz*) p=harfbuzz ;; libfontconfig*) p=fontconfig ;; libfreetype*) p=freetype2 ;; *) p=$lib ;;
        esac
      else
        case "$lib" in
          libvulkan*) p=libvulkan1 ;; libwayland*) p=libwayland-client0 ;; libxkbcommon*) p=libxkbcommon0 ;; libxcb-randr*) p=libxcb-randr0 ;; libxcb*) p=libxcb1 ;;
          libharfbuzz*) p=libharfbuzz0b ;; libfontconfig*) p=libfontconfig1 ;; libfreetype*) p=libfreetype6 ;; *) p=$lib ;;
        esac
      fi
      case " $pkgs " in *" $p "*) ;; *) pkgs="$pkgs $p" ;; esac
    done
  fi
fi
if [ -n "$command_only" ]; then rm -rf "$work/out/bin/aluco-window" "$work/out/lib" "$work/out/share/aluco/fonts"; fi

now=$(version_now)
mkdir -p "$base/versions"
rm -rf "$base/versions/.new"
cp -R "$work/out" "$base/versions/.new"
if [ -d "$base/versions/$new" ]; then mv "$base/versions/$new" "$base/versions/.old"; fi
mv "$base/versions/.new" "$base/versions/$new"
rm -rf "$base/versions/.old"
point "versions/$new" "$base/current"
if [ -n "$now" ] && [ "$now" != "$new" ]; then point "versions/$now" "$base/previous"; fi
link_up

# This version and the one before it stay. Older ones go.
keep=$(basename "$(readlink "$base/previous" 2>/dev/null || echo none)")
for d in "$base"/versions/*; do
  v=$(basename "$d")
  [ "$v" = "$new" ] || [ "$v" = "$keep" ] || rm -rf "$d"
done

if [ -n "$now" ] && [ "$now" != "$new" ]; then say "Aluco went from $now to $new."; else say "Aluco $new is installed."; fi
if [ -n "$(printf %s "$missing" | tr -d ' \n')" ]; then
  say "Only the command, because the window needs something this system doesn't have:$pkgs"
  say "Install that and run this again for the window."
fi
case ":$PATH:" in
  *":$bin:"*) if [ -n "$command_only" ]; then say "Try: aluco status"; else say "Try: aluco status, or aluco app for the window"; fi ;;
  *) say "Your shell doesn't look in $bin yet. Add this line to its startup file:"; say "  export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
esac
exit 0
}
