"""Other machines having a bad day: a connection that drops, a chatty login, a changed key, and two
people asking at once."""

from __future__ import annotations

import contextlib
import os
import signal
import subprocess
import time
from pathlib import Path

import pytest

from home import row

pytestmark = pytest.mark.ssh


@pytest.fixture
def far(home, server):
    far = server.add("build-box")
    far.skill("deploy")
    home.agents()
    home.run("machines", "add", "build-box")
    return far


def slow_prox(far, seconds: float):
    far.skill("prox", body="Use prox 0.5.1.\n", cli=("prox", "0.5.1"))
    far.cli("prox", "0.6.0")
    tool = next(p for p in far.path.rglob("prox") if p.is_file())
    text = tool.read_text().split("\n", 1)
    tool.write_text(f'{text[0]}\n[ "$1" = --version ] || {{ echo run >> {far.path}/runs; sleep {seconds}; }}\n{text[1]}')
    return tool


def drop(server):
    """Ends every open connection, as when a laptop's lid closes, and keeps taking new ones. sshd
    can hand a connection on to a child of its own, so those go too, but not what runs in it."""
    parents, names = {}, {}
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                name, rest = (p / "stat").read_text().split("(", 1)[1].rsplit(")", 1)
            except OSError:
                continue
            parents[int(p.name)], names[int(p.name)] = int(rest.split()[1]), name
    found = {server.running[-1].pid}
    while more := {p for p, up in parents.items() if up in found and names[p].startswith("sshd")} - found:
        found |= more
    assert len(found) > 1, "there was no connection to drop"
    for p in found - {server.running[-1].pid}:
        # Ending one can end the next before its turn comes.
        with contextlib.suppress(ProcessLookupError):
            os.kill(p, signal.SIGKILL)


def until(what, seconds=20):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if what():
            return True
        time.sleep(0.05)
    return False


def test_a_connection_that_drops_during_a_change(home, server, far):
    """The far machine carries on alone, and says how it went when it's asked again."""
    slow_prox(far, 1.5)
    before = far.read(".agents/skills/prox/SKILL.md")
    pre = home.run("--json", "-m", "build-box", "update", "prox").json
    began = len((far.path / "runs").read_text().split())
    p = subprocess.Popen(home.command("-m", "build-box", "update", "prox", "--apply", pre["id"]), env=home.environment(), cwd=home.bait, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    changes = far.path / ".local/state/aluco/changes/1/change.json"
    assert until(changes.exists), (began, p.poll())
    drop(server)
    _, err = p.communicate(timeout=40)
    assert p.returncode == 1 and "aluco -m build-box history" in err, err
    assert until(lambda: [r["ended"] for r in home.run("--json", "-m", "build-box", "history").json[0]["results"]] == ["done"])
    assert "0.6.0" in far.read(".agents/skills/prox/SKILL.md")
    home.run("-m", "build-box", "undo", "--yes")
    assert far.read(".agents/skills/prox/SKILL.md") == before


def test_two_changes_at_once(home, server, far):
    """The second waits for nothing and breaks nothing: it says another is being made."""
    slow_prox(far, 1.5)
    pre = home.run("--json", "-m", "build-box", "update", "prox").json
    p = subprocess.Popen(home.command("-m", "build-box", "update", "prox", "--apply", pre["id"]), env=home.environment(), cwd=home.bait, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert until((far.path / ".local/state/aluco/changes/1/change.json").exists)
    r = home.run("-m", "build-box", "off", "deploy", "--yes", code=1)
    assert "another change" in r.err, r.err
    out, err = p.communicate(timeout=40)
    assert p.returncode == 0 and "Done" in out, err


def test_a_login_that_talks(home, server, far):
    """Lines that a shell's startup files print come before the answer."""
    enter = server.folder / "build-box-enter"
    enter.write_text(enter.read_text().replace("#!/bin/sh\n", "#!/bin/sh\necho 'Welcome to [build-box]!'\necho '{ 3 updates'\necho noise >&2\n"))
    st = home.run("--json", "-m", "build-box", "status").json
    assert row(st, "deploy")
    assert "Done" in home.run("-m", "build-box", "off", "deploy", "--yes").out
    assert "Turn off deploy" in home.run("-m", "build-box", "history").out
    (far.path / ".local/bin/aluco").unlink()
    assert "isn't there" in home.run("-m", "build-box", "status").out
    home.run("machines", "setup", "build-box")
    assert "deploy" in home.run("-m", "build-box", "status").out


def test_a_machine_whose_key_changed(home, server, far):
    known = server.folder / "known_hosts"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(server.folder / "other")], check=True)
    known.write_text(known.read_text().split(" ")[0] + " " + " ".join((server.folder / "other.pub").read_text().split()[:2]) + "\n")
    r = home.run("-m", "build-box", "status", code=1)
    assert "another SSH key than before" in r.err, r.err
    known.write_text("")
    r = home.run("-m", "build-box", "status", code=1)
    assert "ssh build-box" in r.err, r.err


def test_a_lot_of_skills_far_away(home, server, far):
    for i in range(400):
        far.skill(f"skill-{i:03}", body="line\n" * 50)
    began = time.monotonic()
    st = home.run("--json", "-m", "build-box", "status").json
    assert len(st["skills"]) == 401 and time.monotonic() - began < 5
