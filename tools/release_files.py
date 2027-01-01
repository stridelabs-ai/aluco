"""Checks that a release's folder holds exactly the files it should, and nothing that was cut short.

    python3 tools/release_files.py v0.2.0 dist
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

SMALLEST = 1024 * 1024


def expected(version: str) -> set[str]:
    names = {"install.sh"}
    for cpu, deb in (("x86_64", "amd64"), ("aarch64", "arm64")):
        archive = f"aluco-{version}-linux-{cpu}.tar.gz"
        names |= {archive, f"{archive}.sha256", f"aluco_{version}_{deb}.deb", f"aluco-{version}-1-{cpu}.pkg.tar.zst"}
    return names


def trouble(version: str, folder: Path) -> list[str]:
    have = {p.name for p in folder.iterdir()}
    want = expected(version)
    out = [f"{n} is missing" for n in sorted(want - have)] + [f"{n} shouldn't be there" for n in sorted(have - want)]
    for name in sorted(have & want):
        p = folder / name
        if name.endswith((".gz", ".deb", ".zst")) and p.stat().st_size < SMALLEST:
            out.append(f"{name} is too small")
        if name.endswith(".sha256"):
            archive = folder / name.removesuffix(".sha256")
            if archive.exists() and hashlib.sha256(archive.read_bytes()).hexdigest() != p.read_text().split()[0]:
                out.append(f"{name} doesn't match its archive")
    return out


if __name__ == "__main__":
    found = trouble(sys.argv[1].removeprefix("v"), Path(sys.argv[2]))
    print("\n".join(found) or "Every file is there.")
    sys.exit(bool(found))
