"""The last check before a release is public."""

import hashlib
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
