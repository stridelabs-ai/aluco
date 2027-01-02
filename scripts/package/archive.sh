#!/usr/bin/env bash
# Packs a staged tree as the archive that install.sh takes:
#   scripts/package/archive.sh VERSION STAGE OUT
set -euo pipefail
# Everyone has to be able to read what gets packed, whatever the umask of the shell this runs in.
umask 022
version=$1 stage=$2 out=$3
name=aluco-$version-linux-$(uname -m)
mkdir -p "$out"
tar -C "$stage" --owner=0 --group=0 --numeric-owner --sort=name --transform "s|^\.|$name|" -czf "$out/$name.tar.gz" .
(cd "$out" && sha256sum "$name.tar.gz" > "$name.tar.gz.sha256")
cp install.sh "$out/"
ls -l "$out"
