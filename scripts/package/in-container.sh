#!/usr/bin/env bash
# The part of try-install.sh that runs inside the clean system.
set -euo pipefail
version=$1 only=${2:-}
fail() { echo "FAILED: $*" >&2; exit 1; }
useradd -m tester 2>/dev/null || true
h=/home/tester
mkdir /work && cp /dist/* /work/ && chown -R tester /work && chmod 755 /work
archive=$(basename /work/aluco-*-linux-*.tar.gz)
me() { su tester -c "cd /tmp; export PATH=\$HOME/.local/bin:\$PATH; $1"; }

echo "== refuses root, and an archive that was changed"
sh /work/install.sh 2>/dev/null && fail "it ran as root"
mkdir /bad && cp /work/* /bad/ && printf x >> "/bad/$archive" && chmod -R a+rX /bad
me "sh /bad/install.sh" 2>/dev/null && fail "it took a changed archive"
[ ! -e $h/.local ] || fail "a refused install left something behind"

echo "== a system without the window's libraries gets the command"
out=$(me "sh /work/install.sh"); echo "$out"
grep -q "Only the command" <<<"$out" || fail "it didn't say the window is missing"
[ "$(me 'aluco --version')" = "aluco $version" ] || fail "wrong version"
me "aluco status" | grep -q "No skills are installed here yet" || fail "status"
me "mkdir -p ~/.agents/skills/deploy; printf -- '---\nname: deploy\ndescription: x\n---\n' > ~/.agents/skills/deploy/SKILL.md"
me "aluco status" | grep -q deploy || fail "status with a skill"
if [[ $version == *-test* ]]; then
  { me "aluco off deploy --agent codex --yes" 2>&1 || true; } | grep -q "only reads" || fail "a test build should only read"
  [ ! -e $h/.codex ] || fail "a test build wrote something"
  me "aluco allow-changes" >/dev/null
fi
me "aluco off deploy --agent codex --yes" >/dev/null
grep -q deploy $h/.codex/config.toml || fail "off"
me "aluco undo --yes" >/dev/null
[ ! -e $h/.codex/config.toml ] || fail "undo"

if [ -z "$only" ]; then
  echo "== with a desktop's libraries, the window too"
  if command -v pacman >/dev/null; then
    pacman -Syu --noconfirm --needed wayland libxkbcommon libxcb freetype2 harfbuzz fontconfig vulkan-icd-loader vulkan-swrast ttf-dejavu desktop-file-utils xorg-server-xvfb >/tmp/packages.log 2>&1 || { tail /tmp/packages.log; fail "packages"; }
  else
    { apt-get update && apt-get install -y --no-install-recommends libwayland-client0 libxkbcommon0 libxcb1 libxcb-randr0 libfreetype6 libharfbuzz0b libfontconfig1 libvulkan1 mesa-vulkan-drivers fonts-dejavu-core desktop-file-utils xvfb xauth; } >/tmp/packages.log 2>&1 || { tail /tmp/packages.log; fail "packages"; }
  fi
  out=$(me "sh /work/install.sh"); echo "$out"
  grep -q "aluco app" <<<"$out" || fail "the window wasn't installed"
  desktop-file-validate $h/.local/share/applications/aluco.desktop
  [ -f $h/.local/share/icons/hicolor/256x256/apps/aluco.png ] || fail "no icon"
  me "xvfb-run -a sh -c 'aluco app; sleep 6; pgrep -x aluco-window >/dev/null'" || { cat $h/.local/state/aluco/window.log; fail "the window didn't stay open"; }
  me "pkill -x aluco-window" || true
fi

echo "== update, go back, update again"
last=9; [[ $version == *9 ]] && last=8
next=${version%?}$last
mkdir /next && tar -xzf "/work/$archive" -C /next
mv /next/* "/next/aluco-$next-linux"
# The same program under another number of the same length.
sed -i "s/$version/$next/g" /next/*/bin/aluco
(cd /next && tar -czf "aluco-$next-linux-$(uname -m).tar.gz" "aluco-$next-linux" && rm -r "aluco-$next-linux" && sha256sum ./*.tar.gz > "aluco-$next-linux-$(uname -m).tar.gz.sha256")
me "aluco self-update --from /next/aluco-$next-linux-$(uname -m).tar.gz"
[ "$(me 'aluco --version')" = "aluco $next" ] || fail "update"
me "aluco self-update --back"
[ "$(me 'aluco --version')" = "aluco $version" ] || fail "going back"
me "aluco self-update --back"
[ "$(ls $h/.local/share/aluco/versions | wc -l)" = 2 ] || fail "old versions piled up"

echo "== remove"
me "aluco uninstall --yes"
# Only a test build has settings by now, from allow-changes. A release has no ~/.config yet.
places=($h/.local); [ ! -d $h/.config ] || places+=($h/.config)
left=$(find "${places[@]}" -not -type d -not -path '*/.local/state/*' -not -path '*/.config/aluco/*' -not -path '*/.cache/*' | sort)
[ -z "$left" ] || fail "left behind: $left"
[ -f $h/.agents/skills/deploy/SKILL.md ] || fail "a skill went with it"
echo "ok: $(. /etc/os-release; echo "$PRETTY_NAME")"
