"""The real window, driven through its control socket. Needs a Vulkan driver, which can be a
software one (`mesa-vulkan-drivers`)."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import time

import pytest

from home import REPO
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
        for page, sign in [("Updates 6", "Newer on GitHub"), ("Problems 4", "craze loads twice in Claude"), ("Installers", "CLIs that bring skills"), ("Skills 16", "web-design-guidelines")]:
            w.click(page)
            w.see(sign)
            assert [n for n in w.nodes() if n.x + n.w > 961] == [], page


PAGES = ["Updates", "Problems", "Installers", "Machines", "History", "Skills"]


@pytest.mark.parametrize("width", [960, 729, 700, 500, 420])
def test_a_tiling_desktop_resizes_it(busy, width):
    """Hyprland and sway halve a window when a second one opens, and nobody presses anything. In
    every width, skills keep their names and nothing runs off the side."""
    skills = [k["name"] for k in busy.status()["skills"]]
    with Window(busy, width=1500) as w:
        w.see("Installed by")
        w.ask(do="resize", x=width, y=760)
        w.wait_for(lambda: not w.find("Installed by"), "the narrow layout")
        for page in PAGES:
            w.click(next(n.name for n in w.nodes() if n.name.split()[:1] == [page]))
            w.settle()
            assert [n for n in w.nodes() if n.x + n.w > width + 1] == [], page
        wide = {n.name: n.w for n in w.nodes() if n.role == "button"}
        for name in skills:
            assert wide.get(name, 0) >= 120, f"{name} has {wide.get(name)} points"
        w.ask(do="resize", x=1500, y=800)
        w.see("Installed by")


def test_the_smallest_grid_still_says_and_switches(busy):
    with Window(busy, width=500) as w:
        w.see("gauntlet")
        assert w.find("Off in claude", within="deploy-build")
        w.click("Auto in grok", within="discovery")
        w.see("1 change ready.")


def test_every_page_follows_a_resize():
    # Asking the window anything draws it again, so this can't catch a page that wouldn't have
    # done so by itself. Only `width()` does that; `vp()` doesn't.
    for f in (REPO / "window").glob("*.blood"):
        assert ".vp()" not in f.read_text(), f.name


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


def press_cell(w, skill, agent):
    """Presses a skill's cell in an agent's column."""
    x = w.find(agent, within="Skill").x
    n = next(n for n in w.nodes() if n.name in ("Auto", "Manual", "Off") and abs(n.x - x) < 40 and w.same_line(n, skill))
    w.ask(do="click", x=n.x + 5, y=n.y + 5)


def test_switching_off_and_undoing(busy):
    claude, codex = busy.read(".claude/settings.json"), busy.read(".codex/config.toml")
    with Window(busy) as w:
        w.see("discovery")
        press_cell(w, "discovery", "Claude")
        press_cell(w, "discovery", "Codex")
        w.click("Preview changes")
        w.see("Turn off discovery")
        w.see("~/.claude/settings.json")
        assert busy.read(".claude/settings.json") == claude, "a preview writes nothing"
        w.click("Cancel")
        w.see("2 changes ready.")
        w.click("Preview changes")
        w.click("Go ahead")
        w.see("Undo all")
        assert busy.start("discovery", "claude") == "off" and busy.start("discovery", "codex") == "off"
        w.click("Close")
        w.see("Installed by")
        w.wait_for(lambda: w.line("discovery")[1:3] == ["Off", "Off"], "the grid to catch up")
        assert not w.find("2 changes ready.")
        w.click("History")
        w.click("Undo")
        w.see("Undo: Turn off discovery")
        w.click("Go ahead")
        w.click("Close")
        w.see("Undone")
    assert (busy.read(".claude/settings.json"), busy.read(".codex/config.toml")) == (claude, codex)


def test_a_test_build_asks_before_its_first_change(busy):
    busy.file(".config/aluco/config.toml", 'mine = ["charliek"]\nread_only = true\n')
    with Window(busy) as w:
        w.see("discovery")
        press_cell(w, "discovery", "Codex")
        w.click("Preview changes")
        w.see("Aluco only reads for now")
        assert not w.find("Go ahead")
        w.click("Allow changes")
        w.click("Go ahead")
        w.see("Undo")
    assert busy.start("discovery", "codex") == "off"


def test_updating_what_is_ticked(home):
    home.agents()
    for s in ("gauntlet", "shed", "mine"):
        home.skill(s, body="old\n")
    home.npx_record(gauntlet="charliek/agent-skills", shed="charliek/shed", mine="charliek/shed")
    for s, repo in (("gauntlet", "agent-skills"), ("shed", "shed"), ("mine", "shed")):
        home.release(f"charliek/{repo}", s, "new words\n")
    home.npx(fails_for_real=("shed",), gauntlet="outdated", shed="outdated", mine="outdated")
    home.run("updates")
    with Window(home) as w:
        w.click("Updates 3")
        w.click("Include mine")
        w.click("Review 2 updates")
        w.see("Update 2 skills")
        w.click("Read the changes")
        w.see("+new words")
        w.click("Go ahead")
        w.see("1 of 2 done")
        w.see("GitHub didn't answer")
        assert "new" in home.read(".agents/skills/gauntlet/SKILL.md") and "old" in home.read(".agents/skills/shed/SKILL.md")
        w.click("Undo")
        w.click("Go ahead")
        w.see("Done")
        assert "old" in home.read(".agents/skills/gauntlet/SKILL.md")


def test_fixing_and_ignoring_problems(home):
    home.agents()
    home.skill("old-helper", root=".claude/skills")
    home.link(".claude/skills/gone", "/nowhere")
    with Window(home) as w:
        w.click("Problems 2")
        w.click("Remove the link")
        w.click("Go ahead")
        w.click("Close")
        w.see("Problems 1")
        w.click("Ignore")
        w.see("Problems 0")
        w.click("Show the 1 you ignored")
        w.click("Show it again")
        w.see("Problems 1")
        w.click("Preview the move")
        w.click("Go ahead")
        w.click("Close")
        w.see("Problems 0")
    assert home.start("old-helper", "codex") == "auto"


def test_adding_to_an_empty_machine(home):
    home.agents()
    home.cli("prox", "0.6.0")
    home.releases(prox="0.6.0")
    home.npx()
    home.skill("seed")
    home.publish("charliek/agent-skills", "seed")
    shutil.rmtree(home.path / ".agents")
    shutil.rmtree(home.path / ".claude")
    with Window(home) as w:
        w.click("Choose what to add")
        w.click("Add its skills", within="prox")
        w.click("Go ahead")
        w.click("Close")
        w.click("owner/repo, then skill names")
        w.ask(do="type", text="charliek/agent-skills seed")
        w.click("Preview")
        w.see("Add seed")
        w.click("Go ahead")
        w.click("Close")
        w.see("Skills 2")


def test_leaving_a_finished_change_by_the_page_list(home):
    """Every page has the new skill, with no need to press Close first."""
    home.agents()
    home.cli("prox", "0.6.0")
    home.skill("seed")
    with Window(home) as w:
        w.click("Installers")
        w.click("Add its skills", within="prox")
        w.click("Go ahead")
        w.see("Done")
        w.see("Skills 2")
        w.click("Installers")
        w.see("prox")
        assert not w.find("Add its skills", within="prox")
        w.click("Skills 2")
        w.see("Installed by")
        press_cell(w, "prox", "Codex")
        w.click("Preview changes")
        w.click("Go ahead")
        w.see("Done")
        w.click("Skills 2")
        w.wait_for(lambda: w.find("prox") and w.line("prox")[2] == "Off", "the grid to catch up")
        assert not w.find("1 change ready.")


def test_a_machine_that_cannot_be_read_can_be_tried_again(busy):
    good = busy.read(".config/aluco/config.toml")
    busy.file(".config/aluco/config.toml", "[[machine]]\nname = 'x'\nmine = ['a']\n")
    with Window(busy) as w:
        w.see("This machine couldn't be read.")
        assert not w.find("Reading this machine…")
        assert "Move it to the top of the file" in w.words()
        w.click("Dismiss")
        for page in ("Updates", "Problems", "Installers", "Skills"):
            w.click(page)
            w.see("This machine couldn't be read.")
        w.click("Try again")
        w.see("Dismiss")
        busy.file(".config/aluco/config.toml", good)
        w.click("Try again")
        w.see("gauntlet")
        assert not w.find("This machine couldn't be read.") and not w.find("Dismiss")


def test_whose_a_cli_is(home):
    home.agents()
    home.cli("prox", "0.6.0")
    home.skill("prox", cli=("prox", "0.5.0"))
    home.cli("mystery", "1.0.0")
    home.skill("mystery", cli=("mystery", "0.9.0"))
    home.file(".config/aluco/config.toml", 'mine = ["charliek"]\n')
    with Window(home) as w:
        w.click("Installers")
        w.see("mystery")
        marks = {n.y for n in w.nodes() if n.name == "Third-party"}
        assert len(marks) == 1 and 0 < marks.pop() - w.find("mystery").y < 40, "only mystery is someone else's"
        w.click("Skills 2")
        w.see("All 2")
        w.click("mystery")
        w.see("The mystery command, third-party")
        w.click("Update")
        w.see("Left out")
        assert '[cli.mystery]' in w.words() and 'repo = "OWNER/REPO"' in w.words()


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
    busy.env |= {k: os.environ[k] for k in ("DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "XAUTHORITY", "VK_ICD_FILENAMES", "LD_LIBRARY_PATH") if k in os.environ}
    busy.run("app")
    found = subprocess.run(["pgrep", "-f", f"aluco-window --root {busy.path}"], capture_output=True, text=True).stdout.split()
    assert found
    subprocess.run(["kill", *found], check=True)


@pytest.mark.ssh
def test_other_machines(busy, server):
    far = server.add("build-box")
    far.skill("deploy")
    busy.skill("deploy")
    busy.run("off", "deploy", "--agent", "codex", "--yes")
    bare = server.add("new-box", aluco=False)
    busy.run("machines", "add", "build-box")
    with Window(busy) as w:
        w.click("Machines 1")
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
        w.click("Match deploy")
        w.click("Preview 1 change")
        w.see("Turn off deploy on build-box")
        w.click("Go ahead")
        w.click("Close")
        w.wait_for(lambda: w.find("What differs on build-box") and not w.find("Match deploy"), "the difference to go")
        assert far.start("deploy", "codex") == "off"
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
