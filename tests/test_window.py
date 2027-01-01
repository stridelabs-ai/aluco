"""The real window, driven through its control socket. Needs a Vulkan driver, which can be a
software one (`mesa-vulkan-drivers`)."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import time

import pytest

from try_machine import build
from window import WINDOW, Window

pytestmark = [pytest.mark.window, pytest.mark.skipif(not WINDOW.exists(), reason="the window isn't built")]


@pytest.fixture
def busy(home):
    build(home.path, home)
    home.run("updates")
    return home


def test_it_shows_what_the_command_says(busy):
    st = busy.status()
    with Window(busy) as w:
        w.see("gauntlet")
        words = {"auto": "Auto", "manual": "Manual", "off": "Off", "missing": "None"}
        for k in st["skills"]:
            line = w.line(k["name"])
            want = ["Twice" if c["twice"] else words[c["start"]] for c in k["cells"]]
            assert line[1:6] == want, k["name"]
        for a in st["agents"]:
            assert w.find(f"finds {a['finds']}", within=a["label"]) if a["id"] != "craze" else True


def test_every_page_opens_and_fits_a_narrow_window(busy):
    with Window(busy, width=960) as w:
        for page, sign in [("Updates 6", "Newer on GitHub"), ("Problems 4", "craze loads twice in Claude"), ("Installers", "Your CLIs"), ("Skills 16", "web-design-guidelines")]:
            w.click(page)
            w.see(sign)
            assert [n for n in w.nodes() if n.x + n.w > 961] == [], page


def test_filters_and_find(busy):
    with Window(busy) as w:
        w.click("Third-party 3")
        w.wait_for(lambda: not w.find("gauntlet"), "the other skills to go")
        assert w.find("frontend-design")
        w.click("All 16")
        w.click("Skill name")
        w.ask(do="type", text="gaun")
        w.wait_for(lambda: not w.find("shed"), "the list to narrow")
        assert w.find("gauntlet")


def test_a_press_waits_and_writes_nothing(busy):
    before = busy.read(".claude/settings.json")
    with Window(busy) as w:
        w.see("discovery")
        x = w.find("Claude", within="Skill").x
        n = next(n for n in w.nodes() if n.name == "Auto" and abs(n.x - x) < 40 and w.same_line(n, "discovery"))
        w.ask(do="click", x=n.x + 5, y=n.y + 5)
        w.see("1 change ready.")
        w.see("Nothing is written yet.")
        assert busy.read(".claude/settings.json") == before
        w.click("Discard")
        w.wait_for(lambda: not w.find("1 change ready."), "the change to go")


def test_one_skills_page(busy):
    with Window(busy) as w:
        w.click("gauntlet")
        w.see("charliek/agent-skills on GitHub")
        w.see("Auto, though marked manual")
        w.see("~/.codex/config.toml")
        w.click("Back to all skills")
        w.see("Installed by")


def test_trouble_is_shown_and_the_window_stays(busy, tmp_path):
    with Window(busy) as w:
        w.see("gauntlet")
        busy.file(".config/aluco/config.toml", "not = = toml")
        w.click("Problems 4")
        w.click("Check again")
        w.wait_for(lambda: "Your Aluco settings have a problem" in w.words(), "the reason")
        assert w.find("craze loads twice in Claude"), "the last good answer stays on screen"


@pytest.mark.skipif(not shutil.which("ssh"), reason="needs ssh")
def test_a_machine_that_never_answers_doesnt_freeze_it(busy, tmp_path):
    """SSH to something that takes the connection and then says nothing."""
    silent = socket.create_server(("127.0.0.1", 0))
    port = silent.getsockname()[1]
    slow = tmp_path / "slow"
    slow.write_text(f"#!/bin/sh\nexec ssh -F /dev/null -o BatchMode=yes -o ConnectTimeout=3 -p {port} 127.0.0.1 aluco\n")
    slow.chmod(0o755)
    with Window(busy, command=slow) as w:
        w.see("Reading this machine…")
        worst = 0.0
        started = time.monotonic()
        while w.ask(do="idle")["busy"]:
            t = time.monotonic()
            w.click("Updates")
            w.click("Skills")
            worst = max(worst, time.monotonic() - t)
            assert time.monotonic() - started < 15, "ssh's own time limit didn't end it"
        assert time.monotonic() - started > 2, "ssh gave up before the test could tell"
        assert worst < 0.5, f"a press took {worst:.2f} seconds"
        w.wait_for(lambda: w.find("Dismiss"), "the reason")
    silent.close()


def test_the_command_opens_it(busy, tmp_path):
    """`aluco app` starts the window by itself and comes back."""
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        pytest.skip("needs a display")
    busy.env |= {k: os.environ[k] for k in ("DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR") if k in os.environ}
    busy.run("app")
    found = subprocess.run(["pgrep", "-f", f"aluco-window --root {busy.path}"], capture_output=True, text=True).stdout.split()
    assert found
    subprocess.run(["kill", *found], check=True)


@pytest.mark.ssh
def test_other_machines(busy, server):
    far = server.add("build-box")
    far.skill("deploy")
    bare = server.add("new-box", aluco=False)
    busy.run("machines", "add", "build-box")
    with Window(busy) as w:
        w.click("Machines 2")
        w.see("Connected")
        w.click("Machine to add")
        w.ask(do="type", text="new-box")
        w.click("Add machine")
        w.see("Needs setup")
        w.click("Set it up")
        w.see("Set up new-box?")
        assert not (bare.path / ".local/bin/aluco").exists()
        w.click("Copy it there")
        w.wait_for(lambda: not w.find("Needs setup"), "new-box to connect")
        w.click("Compare", within="build-box")
        w.see("What differs on build-box")
        w.wait_for(lambda: w.find("gauntlet"), "the differences")
        w.click("Open", within="build-box")
        w.see("Back to this machine")
        w.see("Skills 1")
        assert w.find("deploy") and not w.find("gauntlet")
        server.stop(0)
        w.click("Problems 0") if w.find("Problems 0") else w.click("Problems 1")
        w.click("Check again")
        w.see("Try again")
        w.click("Back to this machine")
        w.see("gauntlet")
