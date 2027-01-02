"""Opening the window: where there's no desktop, and on another machine."""

from __future__ import annotations

import os
import subprocess

import pytest

from window import WINDOW, Window

pytestmark = [pytest.mark.window, pytest.mark.skipif(not WINDOW.exists(), reason="the window isn't built")]


def test_without_a_desktop_it_says_so_and_nothing_stays(home):
    """As over SSH, or in a terminal that outlived its desktop."""
    for display in ({}, {"DISPLAY": ":77"}, {"WAYLAND_DISPLAY": "gone", "XDG_RUNTIME_DIR": str(home.path)}):
        home.env = display
        assert "no desktop here" in home.run("app", code=1).err
    assert subprocess.run(["pgrep", "-f", f"{WINDOW.name} --root {home.path}"], capture_output=True).stdout == b""
    assert len((home.path / ".local/state/aluco/window.log").read_text().splitlines()) < 5


@pytest.mark.ssh
def test_on_another_machine(home, server):
    home.agents()
    home.skill("only-here")
    server.add("build-box").skill("only-there")
    home.run("machines", "add", "build-box")
    with Window(home, machine="build-box") as w:
        w.see("only-there")
        assert not w.find("only-here")
        w.click("Back to this machine")
        w.see("only-here")
    assert "No machine is called" in home.run("-m", "nope", "app", code=1).err


@pytest.mark.ssh
def test_the_command_opens_it_on_another_machine(home, server):
    shown = {k: os.environ[k] for k in ("DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "XAUTHORITY", "VK_ICD_FILENAMES", "LD_LIBRARY_PATH") if k in os.environ}
    if not (shown.get("DISPLAY") or shown.get("WAYLAND_DISPLAY")):
        pytest.skip("needs a display")
    home.agents()
    server.add("build-box")
    home.run("machines", "add", "build-box")
    home.env |= shown
    home.run("-m", "build-box", "app")
    found = subprocess.run(["pgrep", "-f", f"aluco-window --root {home.path} --machine build-box"], capture_output=True, text=True).stdout.split()
    assert found
    subprocess.run(["kill", *found], check=True)
