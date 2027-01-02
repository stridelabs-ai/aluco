"""`--root` keeps everything inside the folder it names."""

from __future__ import annotations

import re
import shutil

import pytest

WRITES = "openat,open,creat,rename,renameat,renameat2,unlink,unlinkat,rmdir,mkdir,mkdirat,symlink,symlinkat,link,linkat,chmod,fchmodat,truncate,utimensat"
ALLOWED = ("/dev/null", "/dev/tty", "/proc/self")


@pytest.mark.skipif(not shutil.which("strace"), reason="needs strace")
def test_nothing_outside_the_root_is_written(home, tmp_path):
    """Watches every file call Aluco and its children make during the widest command."""
    home.agents()
    home.cli("prox", "0.5.1")
    home.releases(prox="0.5.1")
    home.skill("prox", cli=("prox", "0.5.1"))
    home.skill("gauntlet")
    home.npx_record(gauntlet="charliek/agent-skills")
    home.npx(gauntlet="outdated")
    log = tmp_path / "trace"
    home.run("updates", wrap=("strace", "-f", "-qq", "-o", str(log), "-e", f"trace={WRITES}"))
    outside = [line for line in log.read_text().splitlines() if is_write(line) and not inside(line, str(home.path))]
    assert outside == []


def is_write(line: str) -> bool:
    if " = -1 " in line or "+++" in line or "---" in line:
        return False
    if re.search(r"\b(openat|open)\(", line):
        return bool(re.search(r"O_WRONLY|O_RDWR|O_CREAT|O_TRUNC", line))
    return "(" in line


def inside(line: str, root: str) -> bool:
    paths = [p for p in re.findall(r'"([^"]*)"', line) if p.startswith("/")]
    if "symlink" in line:
        paths = paths[-1:]
    # A call with only relative names works from a folder that was itself opened by its full path.
    return all(p.startswith(root) or p.startswith(ALLOWED) for p in paths)


def test_a_child_sees_only_the_throwaway_home(home):
    home.env = {"CODEX_HOME": str(home.bait / ".codex"), "XDG_STATE_HOME": str(home.bait / "state"), "CLAUDE_CONFIG_DIR": str(home.bait / ".claude"), "MISE_DATA_DIR": str(home.bait / "mise")}
    home.cli("prox", "0.5.1")
    home.tool("git", 'env > "$HOME/git-env"; exit 1')
    home.skill("prox", cli=("prox", "0.5.1"))
    st = home.run("--json", "updates").json
    seen = dict(line.split("=", 1) for line in home.read("git-env").splitlines() if "=" in line)
    assert seen["HOME"] == str(home.path)
    assert not {"CODEX_HOME", "XDG_STATE_HOME", "CLAUDE_CONFIG_DIR", "MISE_DATA_DIR", "ALUCO_ROOT"} & seen.keys()
    assert [k["name"] for k in st["skills"]] == ["prox"]


def test_the_variable_works_like_the_flag(home):
    home.skill("prox")
    import subprocess

    from home import ALUCO

    out = subprocess.run([ALUCO, "--json", "status"], env={**home.environment(), "ALUCO_ROOT": str(home.path)}, capture_output=True, text=True, check=True).stdout
    assert f'"home":"{home.path}"' in out and '"sandbox":true' in out
