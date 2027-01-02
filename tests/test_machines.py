"""Other machines, over a real SSH connection to this one."""

from __future__ import annotations

import json
import socket
import time

import pytest

from home import ALUCO, row

pytestmark = pytest.mark.ssh


def rows(home):
    return {r["name"]: r for r in home.run("--json", "machines").json}


def test_reading_another_machine(home, server):
    far = server.add("build-box")
    far.skill("deploy")
    home.run("machines", "add", "build-box")
    st = home.run("--json", "-m", "build-box", "status").json
    assert [k["name"] for k in st["skills"]] == ["deploy"]
    assert st["machine"]["home"] == str(far.path) and not st["kept"]
    assert "deploy" in home.run("-m", "build-box", "status").out
    assert home.status()["skills"] == []


def test_the_list_of_machines(home, server):
    home.agents()
    home.skill("deploy")
    far = server.add("build-box")
    far.skill("deploy")
    far.skill("extra")
    server.add("new-box", aluco=False)
    for name in ("build-box", "new-box", "nowhere"):
        home.run("machines", "add", name)
    with (home.path / ".ssh/config").open("a") as f:
        f.write("Host nowhere\n  HostName 127.0.0.1\n  Port 1\n")
    r = rows(home)
    assert r["build-box"]["reach"] == "connected"
    assert (r["build-box"]["skills"], r["build-box"]["differs"]) == (2, 1)
    assert r["new-box"]["reach"] == "needs_setup"
    assert r["nowhere"]["reach"] == "unreachable" and "doesn't take SSH" in r["nowhere"]["detail"]
    out = home.run("machines").out
    assert "aluco machines setup new-box" in out


def test_one_that_goes_away_shows_what_it_had(home, server):
    far = server.add("build-box")
    far.skill("deploy")
    home.run("machines", "add", "build-box")
    assert rows(home)["build-box"]["reach"] == "connected"
    server.stop()
    r = rows(home)["build-box"]
    assert r["reach"] == "unreachable" and r["skills"] == 1 and r["read_at"] > 0
    st = home.run("--json", "-m", "build-box", "status").json
    assert st["kept"] and st["trouble"] and row(st, "deploy")


def test_a_silent_machine_is_given_up_on_and_holds_nobody_back(home, server):
    far = server.add("build-box")
    far.skill("deploy")
    with socket.create_server(("127.0.0.1", 0)) as silent:
        with (home.path / ".ssh/config").open("a") as f:
            f.write(f"Host silent\n  HostName 127.0.0.1\n  Port {silent.getsockname()[1]}\n")
        home.run("machines", "add", "silent")
        home.run("machines", "add", "build-box")
        began = time.monotonic()
        r = rows(home)
        assert time.monotonic() - began < 15
    assert r["silent"]["reach"] == "unreachable" and r["build-box"]["reach"] == "connected"


def test_setting_one_up(home, server):
    far = server.add("new-box", aluco=False)
    far.skill("deploy")
    home.run("machines", "add", "new-box")
    assert "Nothing changed" in home.run("machines", "setup", "new-box", stdin="n\n").out
    assert not (far.path / ".local/bin/aluco").exists()
    assert "is on new-box" in home.run("machines", "setup", "new-box", stdin="y\n").out
    assert (far.path / ".local/bin/aluco").read_bytes() == ALUCO.read_bytes()
    assert rows(home)["new-box"]["reach"] == "connected"


def test_an_answer_from_another_version_says_so(home, server):
    far = server.add("old-box")
    far.tool("aluco", "echo not json")
    home.run("machines", "add", "old-box")
    assert rows(home)["old-box"]["reach"] == "needs_update"


def test_a_tailscale_sign_in_is_named(home, server):
    server.add("build-box")
    home.run("machines", "add", "build-box")
    home.tool("ssh", 'echo "# Tailscale SSH requires an additional check." >&2; echo "# To authenticate, visit: https://login.tailscale.com/a/x" >&2; exit 255')
    r = rows(home)["build-box"]
    assert r["reach"] == "sign_in" and "fresh sign-in" in r["detail"] and "http" not in r["detail"]


def test_what_differs_and_what_would_match_it(home, server):
    far = server.add("build-box")
    home.agents()
    for h in (home, far):
        h.skill("same")
        h.skill("gauntlet", body="new\n" if h is home else "old\n")
        h.skill("switched")
    home.skill("only-here")
    home.skill("sprocket", cli=("sprocket", "0.5.1"))  # Not a name any real machine has.
    home.skill("notes")
    far.skill("only-there")
    home.npx_record(gauntlet="charliek/agent-skills", only_here="charliek/agent-skills", notes="/work/notes", switched="charliek/agent-skills")
    far.npx_record(gauntlet="charliek/agent-skills", switched="charliek/agent-skills")
    home.file(".codex/config.toml", '[[skills.config]]\nname = "switched"\nenabled = false\n')
    home.run("machines", "add", "build-box")
    found = {d["skill"]: d for d in home.run("--json", "compare", "build-box").json}
    assert found["gauntlet"]["steps"] == ["update:gauntlet"]
    assert found["only-here"]["steps"] == ["add:only-here:charliek/agent-skills"]
    assert found["switched"]["steps"] == ["off:codex:switched"]
    assert found["sprocket"]["steps"] == [] and "sprocket isn't on that machine" in found["sprocket"]["fix"]
    assert found["notes"]["steps"] == [] and "can't copy it" in found["notes"]["fix"]
    assert found["only-there"]["steps"] == []
    assert "same" not in found
    back = {d["skill"]: d for d in home.run("--json", "compare", "build-box", "--back").json}
    assert back["switched"]["steps"] == ["on:codex:switched"]
    home.run("compare", "build-box", "--keep", "switched")
    assert rows(home)["build-box"]["differs"] == len(found) - 1


def test_names_are_passed_safely(home, server, tmp_path):
    far = server.add("build-box")
    home.run("machines", "add", "build-box")
    home.run("machines", "add", "-oProxyCommand=x", code=2)
    home.run("machines", "add", "bad", "--", "-oProxyCommand=touch /tmp/x", code=1)
    assert far.path.exists()


def test_settings_keep_comments(home):
    home.file(".config/aluco/config.toml", '# mine\nmine = ["charliek"] # me\n')
    home.run("machines", "add", "a-box", "me@a-box")
    home.run("machines", "add", "b-box")
    home.run("machines", "remove", "a-box")
    text = home.read(".config/aluco/config.toml")
    assert text.startswith('# mine\nmine = ["charliek"] # me\n') and "a-box" not in text and "b-box" in text
    assert json.loads(home.run("--json", "machines", "remove", "a-box", code=1).out)["error"] == "No machine is called a-box"


def test_saying_whose_skills_are_yours_there(home, server):
    far = server.add("build-box")
    home.run("machines", "add", "build-box")
    assert "on build-box" in home.run("-m", "build-box", "mine", "add", "charliek").out
    assert home.run("--json", "-m", "build-box", "mine").json == ["charliek"]
    assert home.run("--json", "mine").json == []
    assert 'mine = ["charliek"]' in far.read(".config/aluco/config.toml")
    assert "before the slash" in home.run("-m", "build-box", "mine", "add", "a/b", code=1).err
