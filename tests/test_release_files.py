"""What a release is made from: one version everywhere, and a whole set of files."""

import hashlib
import re
import shutil
import subprocess
import sys

from home import REPO

sys.path.insert(0, str(REPO / "tools"))
from release_files import expected, trouble  # noqa: E402


def test_only_a_whole_release_passes(tmp_path):
    for name in expected("1.2.3"):
        (tmp_path / name).write_bytes(b"x" * (1 << 20))
    for cpu in ("x86_64", "aarch64"):
        a = tmp_path / f"aluco-1.2.3-linux-{cpu}.tar.gz"
        (tmp_path / f"{a.name}.sha256").write_text(f"{hashlib.sha256(a.read_bytes()).hexdigest()}  {a.name}\n")
    assert trouble("1.2.3", tmp_path) == []
    (tmp_path / "aluco_1.2.3_amd64.deb").write_bytes(b"cut")
    (tmp_path / "aluco_1.2.2_amd64.deb").write_bytes(b"old")
    (tmp_path / "install.sh").unlink()
    (tmp_path / "aluco-1.2.3-linux-x86_64.tar.gz").write_bytes(b"y" * (1 << 20))
    assert trouble("1.2.3", tmp_path) == [
        "install.sh is missing",
        "aluco_1.2.2_amd64.deb shouldn't be there",
        "aluco-1.2.3-linux-x86_64.tar.gz.sha256 doesn't match its archive",
        "aluco_1.2.3_amd64.deb is too small",
    ]


VERSIONED = ["core/version.blood", "core/package.blood", "cli/package.blood", "window/package.blood"]


def versions(top):
    return {re.search(r'(?:^    version: |^pub const VERSION: str = )"(.*)"$', (top / f).read_text(), re.M)[1] for f in VERSIONED}


def test_the_version_is_the_same_everywhere_and_moves_together(tmp_path):
    assert len(versions(REPO)) == 1
    for f in [*VERSIONED, "scripts/release/update-version.sh"]:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / f, tmp_path / f)
    subprocess.run([tmp_path / "scripts/release/update-version.sh", "v9.8.7-rc1"], check=True)
    assert versions(tmp_path) == {"9.8.7-rc1"}
