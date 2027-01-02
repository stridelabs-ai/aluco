"""install.sh as people run it from the web, `curl ... | sh`, with a pretend GitHub behind it."""

from __future__ import annotations

import hashlib
import os
import platform
import subprocess
import tarfile
from pathlib import Path

import pytest

from home import REPO

SCRIPT = (REPO / "install.sh").read_bytes()
CPU = {"x86_64": "x86_64", "aarch64": "aarch64", "arm64": "aarch64"}[platform.machine()]

# Serves $WEB/releases, and answers for the newest release as GitHub does: with where it sent you.
CURL = """#!/bin/sh
out='' url='' asked=''
while [ $# -gt 0 ]; do
  case "$1" in
    -w) asked=1; shift ;;
    -o|-fsSLo) out=$2; shift ;;
    --retry) shift ;;
    -*) ;;
    *) url=$1 ;;
  esac
  shift
done
path=${url#https://github.com/stridelabs-ai/aluco/}
[ "$path" != "$url" ] || { echo "asked for $url" >&2; exit 6; }
if [ -n "$asked" ]; then
  tag=$(cat "$WEB/newest" 2>/dev/null)
  printf 'https://github.com/stridelabs-ai/aluco/releases%s' "${tag:+/tag/$tag}"
  exit 0
fi
[ -f "$WEB/$path" ] || exit 22
if [ -n "$out" ]; then cp "$WEB/$path" "$out"; else cat "$WEB/$path"; fi
"""


class Web:
    """A home folder, and the releases that its `curl` finds."""

    def __init__(self, top: Path):
        self.home, self.web, self.bin = top / "home", top / "web", top / "bin"
        for d in (self.home, self.web, self.bin):
            d.mkdir()
        # Nothing here came from a package, whatever this machine has.
        for name, text in {"curl": CURL, "pacman": "#!/bin/sh\nexit 1\n", "dpkg-query": "#!/bin/sh\nexit 1\n"}.items():
            (self.bin / name).write_text(text)
            (self.bin / name).chmod(0o755)

    def release(self, version: str) -> Path:
        name = f"aluco-{version}-linux-{CPU}"
        src = self.web / "src" / name / "bin"
        src.mkdir(parents=True)
        (src / "aluco").write_text(f"#!/bin/sh\necho aluco {version}\n")
        (src / "aluco").chmod(0o755)
        to = self.web / "releases/download" / f"v{version}"
        to.mkdir(parents=True)
        archive = to / f"{name}.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(src.parent, name)
        (to / f"{archive.name}.sha256").write_text(f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n")
        (self.web / "newest").write_text(f"v{version}")
        return archive

    def pipe(self, *args: str, script: bytes = SCRIPT) -> subprocess.CompletedProcess:
        env = {"HOME": str(self.home), "WEB": str(self.web), "PATH": f"{self.bin}:/usr/bin:/bin", "ALUCO_ALLOW_ROOT": "1"}
        return subprocess.run(["sh", "-s", "--", *args], input=script, capture_output=True, env=env, cwd=self.home, timeout=30)

    def version(self) -> str:
        return subprocess.check_output([self.home / ".local/bin/aluco", "--version"], text=True).strip()


@pytest.fixture
def web(tmp_path: Path) -> Web:
    return Web(tmp_path)


def test_from_the_web_it_installs_updates_goes_back_and_removes(web):
    web.release("0.0.1")
    r = web.pipe()
    assert r.returncode == 0, r.stderr
    assert b"Aluco 0.0.1 is installed." in r.stdout
    assert web.version() == "aluco 0.0.1"
    assert b"Aluco 0.0.1 is the newest, and you have it." in web.pipe().stdout

    web.release("0.0.2")
    assert b"Aluco went from 0.0.1 to 0.0.2." in web.pipe().stdout
    assert web.version() == "aluco 0.0.2"
    assert web.pipe("--back").returncode == 0
    assert web.version() == "aluco 0.0.1"

    assert web.pipe("--uninstall").returncode == 0
    assert [p for p in web.home.rglob("*") if not p.is_dir()] == []


def test_a_test_build_moves_to_a_release_with_a_lower_number(web):
    web.release("0.1.0-test.52")
    web.pipe()
    assert web.version() == "aluco 0.1.0-test.52"
    web.release("0.0.1")
    web.pipe()
    assert web.version() == "aluco 0.0.1"


def test_before_there_is_a_release_it_says_so(web):
    r = web.pipe()
    assert r.returncode == 1
    assert r.stderr == b"Aluco has no release to download yet.\n"
    assert os.listdir(web.home) == []


@pytest.mark.parametrize("harm", ["changed", "no checksum", "no archive"])
def test_a_download_that_went_wrong_installs_nothing(web, harm):
    archive = web.release("0.0.1")
    if harm == "changed":
        archive.write_bytes(archive.read_bytes() + b"x")
    elif harm == "no checksum":
        archive.with_name(archive.name + ".sha256").unlink()
    else:
        archive.unlink()
    r = web.pipe()
    assert r.returncode == 1
    assert r.stderr
    assert os.listdir(web.home) == []


def test_help_works_without_a_file_to_read_it_from(web):
    r = web.pipe("--help")
    assert r.returncode == 0, r.stderr
    assert b"sh -s -- --command-only" in r.stdout


def test_a_script_that_arrives_cut_short_does_nothing(web):
    """Half of it could remove things, or install part of Aluco, if the shell ran lines as they came."""
    web.release("0.0.1")
    lines = SCRIPT.splitlines(keepends=True)
    start = lines.index(b"{\n")
    assert web.pipe().returncode == 0
    for upto in range(start + 1, len(lines), 7):
        r = web.pipe("--uninstall", script=b"".join(lines[:upto]))
        assert r.returncode != 0, f"line {upto} ran"
        assert r.stdout == b"", f"line {upto} ran"
    assert web.version() == "aluco 0.0.1"
