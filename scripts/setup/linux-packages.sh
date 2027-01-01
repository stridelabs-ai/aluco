#!/usr/bin/env bash
# The system packages that building and testing Aluco needs, on Ubuntu and Arch. Asks for a
# password where you aren't root.
#   scripts/setup/linux-packages.sh command   only what the command needs
#   scripts/setup/linux-packages.sh window    that, and what the window needs
set -euo pipefail
want=${1:-window}
sudo=(); [ "$(id -u)" = 0 ] || sudo=(sudo)
if command -v pacman >/dev/null; then
  pkgs=(base-devel clang lld git uv python strace openssh)
  [ "$want" = window ] && pkgs+=(wayland libxkbcommon libxcb freetype2 harfbuzz fontconfig vulkan-icd-loader vulkan-swrast inter-font ttf-dejavu xorg-server-xvfb patchelf)
  "${sudo[@]}" pacman -Syu --noconfirm --needed "${pkgs[@]}"
else
  pkgs=(clang-19 lld-19 strace openssh-client openssh-server)
  [ "$want" = window ] && pkgs+=(libwayland-dev libfreetype-dev libharfbuzz-dev libfontconfig-dev libxkbcommon-dev libxcb1-dev libxcb-randr0-dev libvulkan1 mesa-vulkan-drivers fonts-inter fonts-dejavu-core xvfb xauth patchelf)
  "${sudo[@]}" apt-get update
  "${sudo[@]}" apt-get install -y --no-install-recommends "${pkgs[@]}"
fi
