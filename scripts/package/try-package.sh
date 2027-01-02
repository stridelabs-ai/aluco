#!/usr/bin/env bash
# Installs the .deb or the Arch package on a clean system, opens the window, and removes it.
#   scripts/package/try-package.sh DIR IMAGE
set -euo pipefail
docker run --rm -i -v "$(realpath "$1"):/dist:ro" "$2" bash -s <<'IN'
set -euo pipefail
fail() { echo "FAILED: $*" >&2; exit 1; }
useradd -m tester 2>/dev/null || true
if command -v pacman >/dev/null; then
  pacman -Syu --noconfirm --needed vulkan-swrast xorg-server-xvfb xorg-xauth ttf-dejavu >/tmp/log 2>&1 || { tail /tmp/log; fail "test tools"; }
  pacman -U --noconfirm /dist/aluco-*.pkg.tar.zst >/tmp/log 2>&1 || { tail /tmp/log; fail "install"; }
  ! grep "permissions differ" /tmp/log || fail "pacman warned about the package's folders"
  remove="pacman -R --noconfirm aluco"
else
  apt-get update >/dev/null && apt-get install -y --no-install-recommends /dist/aluco_*.deb >/tmp/log 2>&1 || { tail /tmp/log; fail "install"; }
  apt-get install -y --no-install-recommends xvfb xauth fonts-dejavu-core >/tmp/log 2>&1 || { tail /tmp/log; fail "test tools"; }
  remove="apt-get remove -y aluco"
fi
su tester -c "aluco status" | grep -q "No skills" || fail "status"
su tester -c "xvfb-run -a sh -c 'aluco app; sleep 6; pgrep -x aluco-window >/dev/null'" || { cat /home/tester/.local/state/aluco/window.log; fail "the window didn't stay open"; }
su tester -c "pkill -x aluco-window" || true
{ su tester -c "aluco self-update" 2>&1 || true; } | grep -q "package manager" || fail "self-update should point at the package manager"
cp -r /dist /tmp/dist && chmod -R a+rX /tmp/dist
{ su tester -c "sh /tmp/dist/install.sh" 2>&1 || true; } | grep -q "already installed as" || fail "install.sh should stop when a package is there"
$remove >/dev/null 2>&1 || fail "remove"
[ -z "$(find /usr -name '*aluco*')" ] || fail "left behind: $(find /usr -name '*aluco*')"
echo "ok: $(. /etc/os-release; echo "$PRETTY_NAME")"
IN
