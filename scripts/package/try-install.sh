#!/usr/bin/env bash
# Proves install.sh on a clean system: install, update, go back and remove, as someone without a
# password.
#   scripts/package/try-install.sh DIR VERSION IMAGE [command]
# DIR holds install.sh and the archive. IMAGE is ubuntu:24.04 or archlinux:latest. `command` skips
# the part that needs the window's libraries downloaded.
set -euo pipefail
dir=$(realpath "$1") version=$2 image=$3 only=${4:-}
here=$(dirname "$(realpath "$0")")
net=(); [ -n "$only" ] && net=(--network none)
docker run --rm "${net[@]}" -v "$dir:/dist:ro" -v "$here/in-container.sh:/in-container.sh:ro" "$image" bash /in-container.sh "$version" "$only"
