"""Changes: nothing happens without a yes, only what was shown happens, and undo brings back every
byte."""

from __future__ import annotations

import json
import os
import subprocess

import pytest

from home import AGENTS, ALUCO, cell, git, row, snapshot

SETTINGS = {
    ".claude/settings.json": '{\n  // mine\n  "model": "opus",\n  "skillOverrides": {\n    "other": "user-invocable-only"\n  }\n}\n',
    ".codex/config.toml": '# mine\nmodel = "x"\n\n[tools]\nweb = true\n',
    ".gemini/config/skills.json": '{ "exclude": [ "other" ] }\n',
    ".grok/config.toml": '[skills]\ndisabled = [\n  "other", # why\n]\n',
    ".craze/config.toml": 'theme = "dark" # mine\n\n[skills.overrides]\nother = "manual"\n',
}


@pytest.fixture
def machine(home):
    home.agents()
    for s in ("deploy", "other"):
        home.skill(s)
    for name, text in SETTINGS.items():
        home.file(name, text, 0o600)
    return home


def skills_and_settings(home):
    """Everything but Aluco's own notes, without the times, which a put-back folder can't keep."""
    return {k: v[:2] + v[3:] if v[0] == "file" else v[:1] + v[2:] if v[0] == "dir" else v for k, v in snapshot(home.path).items() if not k.startswith(".local")}


def go(home, *args):
    """Preview, then yes, the way the window does it."""
    pre = home.run("--json", *args).json
    assert pre["id"] and not pre["empty"], pre
    return home.run("--json", *args, "--apply", pre["id"]).json


def test_off_in_every_agent_and_back(machine):
    before = skills_and_settings(machine)
    pre = machine.run("--json", "off", "deploy").json
    assert [e["file"] for e in pre["edits"]] == ["~/.claude/settings.json", "~/.codex/config.toml", "~/.gemini/config/skills.json", "~/.grok/config.toml", "~/.craze/config.toml"]
    assert skills_and_settings(machine) == before, "a preview writes nothing"
    done = machine.run("--json", "off", "deploy", "--apply", pre["id"]).json
    assert {r["what"] for r in done["results"]} == {"deploy, in Claude", "deploy, in Codex", "deploy, in agy", "deploy, in Grok", "deploy, in craze"}
    for a in AGENTS:
        assert machine.start("deploy", a) == "off"
    for name in SETTINGS:
        assert (machine.path / name).stat().st_mode & 0o777 == 0o600
    assert "// mine" in machine.read(".claude/settings.json") and "# why" in machine.read(".grok/config.toml")
    machine.run("undo", "--yes")
    assert skills_and_settings(machine) == before


def test_nothing_happens_without_a_yes(machine):
    before = skills_and_settings(machine)
    for answer in ("", "\n", "n\n", "what\n"):
        out = machine.run("off", "deploy", stdin=answer).out
        assert "Go ahead? [y/N]" in out and "Nothing changed." in out
    assert skills_and_settings(machine) == before
    assert "Undo it with: aluco undo 1" in machine.run("off", "deploy", stdin="y\n").out


def test_a_stale_preview_is_refused(machine):
    pre = machine.run("--json", "off", "deploy", "--agent", "codex").json
    machine.file(".codex/config.toml", SETTINGS[".codex/config.toml"] + "\n# new\n")
    bad = machine.run("--json", "off", "deploy", "--agent", "codex", "--apply", pre["id"], code=1).json
    assert "since the preview" in bad["error"]
    assert "deploy" not in machine.read(".codex/config.toml")


def test_settings_kept_in_dotfiles_stay_a_link(machine):
    (machine.path / "dotfiles").mkdir()
    (machine.path / ".codex/config.toml").rename(machine.path / "dotfiles/codex.toml")
    machine.link(".codex/config.toml", "../dotfiles/codex.toml")
    go(machine, "off", "deploy", "--agent", "codex")
    assert os.readlink(machine.path / ".codex/config.toml") == "../dotfiles/codex.toml"
    assert "deploy" in machine.read("dotfiles/codex.toml")
    machine.run("undo", "--yes")
    assert machine.read("dotfiles/codex.toml") == SETTINGS[".codex/config.toml"]


def test_undo_after_you_edited_the_file_keeps_your_edit(machine):
    go(machine, "off", "deploy", "--agent", "codex", "--agent", "claude")
    machine.file(".codex/config.toml", machine.read(".codex/config.toml").replace('"x"', '"y"'), 0o600)
    out = machine.run("undo", "--yes").out
    assert "changed since, so only Aluco's own lines go back" in out
    assert machine.read(".codex/config.toml").strip() == SETTINGS[".codex/config.toml"].replace('"x"', '"y"').strip()
    assert machine.read(".claude/settings.json") == SETTINGS[".claude/settings.json"]


def test_a_settings_file_that_wasnt_there(home):
    home.agents()
    home.skill("deploy")
    go(home, "off", "deploy", "--agent", "agy")
    assert json.loads(home.read(".gemini/config/skills.json")) == {"exclude": ["deploy"]}
    home.run("undo", "--yes")
    assert not (home.path / ".gemini/config/skills.json").exists()


def test_craze_has_a_switch_from_the_version_that_brought_it(home):
    home.agents()
    home.skill("deploy")
    home.file(".craze/config.toml", 'theme = "dark" # mine\n')
    go(home, "off", "deploy", "--agent", "craze")
    assert home.read(".craze/config.toml") == 'theme = "dark" # mine\n\n[skills.overrides]\ndeploy = "off"\n'
    assert home.start("deploy", "craze") == "off" and home.start("deploy", "grok") == "auto"
    home.run("undo", "--yes")
    assert home.read(".craze/config.toml") == 'theme = "dark" # mine\n'


def test_what_cant_be_switched_is_left_out_with_why(machine):
    machine.tool("craze", 'echo "craze 0.7.0"')
    pre = machine.run("--json", "change", "off:craze:deploy", "off:codex:nope", "on:codex:deploy", "off:codex:deploy").json
    why = {x["what"]: x["why"] for x in pre["left_out"]}
    assert "no switch" in why["deploy, in craze"]
    assert "no skill called nope" in why["nope, in Codex"]
    assert pre["edits"] or why["deploy, in Codex"] == "It's on already"
    machine.run("off", "nope", code=1)
    machine.run("change", "explode:codex", code=2)
    machine.run("change", "off:codex:--help", code=2)


def test_undo_an_undo_and_an_older_change(machine):
    go(machine, "off", "deploy", "--agent", "codex")
    go(machine, "off", "other", "--agent", "codex")
    machine.run("undo", "1", "--yes")
    assert machine.start("deploy", "codex") == "auto" and machine.start("other", "codex") == "off"
    machine.run("undo", "3", "--yes")
    assert machine.start("deploy", "codex") == "off" and machine.start("other", "codex") == "off"
    history = machine.run("--json", "history").json
    assert [c["id"] for c in history] == ["4", "3", "2", "1"]
    assert "Turn off deploy" in machine.run("history").out


def test_share_a_skill_only_claude_has(home):
    home.agents()
    home.skill("old-helper", root=".claude/skills")
    before = skills_and_settings(home)
    go(home, "share", "old-helper")
    assert all(c["start"] == "auto" for c in row(home.status(), "old-helper")["cells"])
    assert os.readlink(home.path / ".claude/skills/old-helper") == "../../.agents/skills/old-helper"
    home.run("undo", "--yes")
    after = skills_and_settings(home)
    assert {k: v for k, v in after.items() if not k.startswith(".agents")} == {k: v for k, v in before.items() if not k.startswith(".agents")}
    assert not (home.path / ".agents/skills/old-helper").exists()


def modes(home):
    """The permissions of every file and folder but Aluco's own."""
    return {str(p.relative_to(home.path)): oct(p.lstat().st_mode & 0o7777) for p in home.path.rglob("*") if not p.is_symlink() and ".local" not in p.parts}


@pytest.mark.parametrize("umask", [0o077, 0o022])
def test_permissions_stay_as_they_were(machine, umask):
    """Whatever the shell's umask, which a new file would otherwise follow."""
    machine.umask = umask
    d = machine.skill("old-helper", root=".claude/skills")
    machine.file(".claude/skills/old-helper/scripts/run.sh", "#!/bin/sh\n", 0o755)
    machine.file(".claude/skills/old-helper/scripts/shared.txt", "ours\n", 0o664)
    (d / "scripts").chmod(0o2775)  # New files in it go to its group.
    d.chmod(0o755)
    machine.path.joinpath(".claude/settings.json").chmod(0o644)
    machine.path.joinpath(".codex/config.toml").chmod(0o664)
    before = modes(machine)
    go(machine, "off", "deploy", "--agent", "claude", "--agent", "codex")
    assert modes(machine) == before, "a switch"
    machine.run("undo", "--yes")
    assert modes(machine) == before, "undoing a switch"
    go(machine, "share", "old-helper")
    machine.run("undo", "--yes")
    after = modes(machine)
    assert {k: after.get(k) for k in before} == before, "undoing a move"


def test_a_trial_copy_of_a_linked_skill_is_not_open_to_all(updatable):
    """A link's own permissions let everyone write, and say nothing about the folder."""
    at = updatable.path / ".agents/skills/gauntlet"
    at.rename(updatable.path / "dotfiles-gauntlet")
    (updatable.path / "dotfiles-gauntlet").chmod(0o755)
    at.symlink_to(updatable.path / "dotfiles-gauntlet")
    npx = updatable.path / ".local/bin/npx"
    npx.rename(npx.with_name("npx-itself"))
    updatable.tool("npx", 'stat -L -c %a "$HOME/.agents/skills/gauntlet" >> "$(dirname "$0")/../../seen"; exec "$(dirname "$0")/npx-itself" "$@"')
    updatable.run("--json", "update", "gauntlet")
    assert set(updatable.read("seen").split()) == {"755"}


def test_link_a_skill_claude_lacks(home):
    home.agents()
    home.skill("deploy", link_claude=False)
    assert home.start("deploy", "claude") == "missing"
    go(home, "share", "deploy")
    assert home.start("deploy", "claude") == "auto"
    home.run("undo", "--yes")
    assert home.start("deploy", "claude") == "missing"


def test_unlink_only_ever_removes_links_to_skills(home):
    home.agents()
    home.skill("deploy")
    home.link(".claude/skills/gone", "/nowhere")
    home.link("other-link", "/nowhere")
    for path in ("~/.agents/skills/deploy", "~/other-link", "~/.claude/skills/../../other-link"):
        pre = home.run("--json", "unlink", path).json
        assert pre["empty"] and pre["left_out"], path
    go(home, "unlink", "~/.claude/skills/gone")
    assert not (home.path / ".claude/skills/gone").is_symlink()
    home.run("undo", "--yes")
    assert os.readlink(home.path / ".claude/skills/gone") == "/nowhere"


@pytest.fixture
def updatable(home):
    home.agents()
    for s in ("gauntlet", "shed"):
        home.skill(s, body="old\n")
    home.npx_record(gauntlet="charliek/agent-skills", shed="charliek/shed")
    home.release("charliek/agent-skills", "gauntlet", "new\n")
    home.release("charliek/shed", "shed", "new\n")
    home.npx(gauntlet="outdated", shed="outdated")
    home.cli("prox", "0.6.0")
    home.releases(prox="0.6.0")
    home.skill("prox", body="Use prox 0.5.1.\n", cli=("prox", "0.5.1"))
    home.run("updates")
    return home


def test_update_everything_and_take_back_one(updatable):
    before = skills_and_settings(updatable)
    pre = updatable.run("--json", "update", "--all").json
    assert skills_and_settings(updatable) == before, "a trial touches nothing here"
    by = {k["skill"]: k for k in pre["skills"]}
    assert set(by) == {"gauntlet", "shed", "prox"}
    assert by["prox"]["summary"] == "0.5.1 to 0.6.0"
    assert "+new" in by["gauntlet"]["files"][0]["lines"] and by["gauntlet"]["third_party"]
    done = updatable.run("--json", "update", "--all", "--apply", pre["id"]).json
    assert {r["what"]: r["ended"] for r in done["results"]} == {"gauntlet": "done", "shed": "done", "prox": "done"}
    st = updatable.status()
    assert {k["name"]: k["freshness"] for k in st["skills"]} == {"gauntlet": "current", "shed": "current", "prox": "current"}
    updatable.run("undo", done["id"], "gauntlet", "--yes")
    assert "old" in updatable.read(".agents/skills/gauntlet/SKILL.md") and "new" in updatable.read(".agents/skills/shed/SKILL.md")
    lock = json.loads(updatable.read(".agents/.skill-lock.json"))["skills"]
    assert lock["gauntlet"] == json.loads(before[".agents/.skill-lock.json"][-1])["skills"]["gauntlet"]
    updatable.run("undo", done["id"], "--yes")
    assert {k: v for k, v in skills_and_settings(updatable).items()} == before
    assert updatable.run("--json", "history").json[-1]["over"]


def test_an_update_that_fails_leaves_the_old_copy(updatable):
    updatable.npx(fails_for_real=("gauntlet",))
    pre = updatable.run("--json", "update", "gauntlet", "shed").json
    done = updatable.run("--json", "update", "gauntlet", "shed", "--apply", pre["id"], code=1).json
    r = {x["what"]: x for x in done["results"]}
    assert r["gauntlet"]["ended"] == "failed" and r["gauntlet"]["detail"] == "GitHub didn't answer"
    assert r["shed"]["ended"] == "done"
    assert "old" in updatable.read(".agents/skills/gauntlet/SKILL.md")
    assert updatable.start("gauntlet", "claude") == "auto"


def test_an_update_that_isnt_what_you_read_is_put_back(updatable):
    """The text tells every agent what to do, so only what was shown may land."""
    updatable.npx(moved=("gauntlet",))
    pre = updatable.run("--json", "update", "gauntlet").json
    done = updatable.run("--json", "update", "gauntlet", "--apply", pre["id"], code=1).json
    assert "since the preview" in done["results"][0]["detail"]
    assert "old" in updatable.read(".agents/skills/gauntlet/SKILL.md")


def test_an_edited_skill_warns_and_your_version_comes_back(updatable):
    f = updatable.path / ".agents/skills/gauntlet/SKILL.md"
    f.write_text(f.read_text() + "mine\n")
    assert row(updatable.status(), "gauntlet")["freshness"] == "edited"
    assert "gauntlet" not in updatable.run("update", "--all").out.split("Left out")[0]
    pre = updatable.run("--json", "update", "gauntlet").json
    assert "You changed this copy" in pre["skills"][0]["warning"]
    updatable.run("update", "gauntlet", "--apply", pre["id"])
    assert "mine" not in f.read_text()
    updatable.run("undo", "--yes")
    assert "mine" in f.read_text()


def test_a_cli_that_is_behind_itself_is_left_out(home):
    home.agents()
    home.cli("prox", "0.5.1")
    home.releases(prox="0.6.0")
    home.skill("prox", body="Use prox 0.5.1.\n", cli=("prox", "0.5.1"))
    home.run("updates")
    pre = home.run("--json", "update", "prox").json
    assert pre["empty"] and "prox itself is behind" in pre["left_out"][0]["why"]


def test_add_from_a_repo_and_from_a_cli(home):
    home.agents()
    home.cli("prox", "0.6.0")
    home.npx()
    (home.bait.parent / "github/charliek").mkdir(parents=True)
    home.skill("seed")
    home.publish("charliek/agent-skills", "seed")
    home.release("charliek/agent-skills", "gauntlet", "new\n")
    home.release("charliek/agent-skills", "html", "new\n")
    before = skills_and_settings(home)
    pre = home.run("--json", "change", "add:gauntlet:charliek/agent-skills", "cli:prox", "add:seed:charliek/agent-skills").json
    assert pre["title"] == "Add 2 skills"
    assert pre["left_out"] == [{"what": "seed", "why": "It's here already"}]
    go(home, "change", "add:gauntlet:charliek/agent-skills", "cli:prox")
    st = home.status()
    for s in ("gauntlet", "prox"):
        assert [c["start"] for c in row(st, s)["cells"]] == ["auto"] * 5
    assert not any(k["name"] == "html" for k in st["skills"])
    home.run("undo", "--yes")
    left = skills_and_settings(home)
    assert set(left) - set(before) <= {".agents/.skill-lock.json"}
    go(home, "add", "charliek/agent-skills")
    assert {k["name"] for k in home.status()["skills"]} == {"seed", "gauntlet", "html"}


@pytest.fixture
def source(home):
    """A repo with one skill to add, and nothing here yet."""
    home.agents()
    home.npx()
    repo = home.bait.parent / "github/charliek/agent-skills"
    repo.mkdir(parents=True)
    git(repo, "init", "-q")
    home.release("charliek/agent-skills", "gauntlet", "new\n")
    return home


def shim_homes(home):
    """The home folder each run of a mise shim had."""
    f = home.path / "shim-ran"
    return f.read_text().splitlines() if f.exists() else []


def test_a_trial_never_runs_a_mise_shim(source):
    """A shim can install tools and set folders that lead back here, before anyone said yes."""
    source.from_mise("npx")
    source.cli("prox", "0.6.0")
    source.from_mise("prox")
    pre = source.run("--json", "change", "add:gauntlet:charliek/agent-skills", "cli:prox").json
    assert pre["left_out"] == [] and {k["skill"] for k in pre["skills"]} == {"gauntlet", "prox"}
    assert set(shim_homes(source)) <= {str(source.path)}, "only ever asked its version, at home"
    go(source, "change", "add:gauntlet:charliek/agent-skills", "cli:prox")
    assert source.start("gauntlet", "claude") == source.start("prox", "claude") == "auto"
    assert set(shim_homes(source)) == {str(source.path)}


@pytest.mark.parametrize("path", ["{shims}/:/usr/bin", "{linked}:/usr/bin", "{bin}"], ids=["a slash at the end", "a link to a shim", "not on PATH"])
def test_a_mise_shim_is_known_however_it_is_found(source, path):
    source.from_mise("npx")
    shims = source.path / ".local/share/mise/shims"
    source.link("linked/npx", str(shims / "npx"))
    source.file("linked/other")
    source.env["PATH"] = path.format(shims=shims, linked=source.path / "linked", bin=source.path / ".local/bin")
    pre = source.run("--json", "add", "charliek/agent-skills").json
    assert pre["left_out"] == [] and [k["skill"] for k in pre["skills"]] == ["gauntlet"]
    assert shim_homes(source) == []


@pytest.mark.parametrize("where", [{"shims": "elsewhere"}, {"mise": "opt/mise/bin/mise"}, {"mise": ".local/bin/mise-v2026.12.3-linux-x64"}], ids=["shims", "mise", "a versioned mise"])
def test_mise_kept_somewhere_else(source, where):
    """`MISE_SHIMS_DIR` and the system's shims can be anywhere, and mise needn't be on `PATH`."""
    source.from_mise("npx", **where)
    pre = source.run("--json", "add", "charliek/agent-skills").json
    assert pre["left_out"] == [] and [k["skill"] for k in pre["skills"]] == ["gauntlet"]
    assert shim_homes(source) == []


@pytest.mark.parametrize("state, why", [
    ("missing", "npx comes from mise, which hasn't installed it. Try: mise install"),
    ("broken", "npx comes from mise, which said: Config files are not trusted."),
])
def test_a_tool_mise_cant_run_says_why(source, state, why):
    """Another copy further along the path isn't the one that would make the change."""
    source.from_mise("npx", state=state)
    source.file("other/npx", "#!/bin/sh\nexit 0\n", 0o755)
    source.env["PATH"] = source.env["PATH"].replace(":", f":{source.path}/other:", 1)
    pre = source.run("--json", "add", "charliek/agent-skills").json
    assert pre["empty"] and why in pre["left_out"][0]["why"]
    assert shim_homes(source) == []


def test_a_tool_only_some_projects_take_from_mise(source):
    """Its shim goes on to the next copy, so a trial does too, whatever else mise is missing."""
    source.file("other/npx", source.read(".local/bin/npx"), 0o755)
    source.from_mise("npx", state="inactive")
    source.env["PATH"] = source.env["PATH"].replace(":", f":{source.path}/other:", 1)
    pre = source.run("--json", "add", "charliek/agent-skills").json
    assert pre["left_out"] == [] and [k["skill"] for k in pre["skills"]] == ["gauntlet"]
    assert shim_homes(source) == []


@pytest.mark.parametrize("prox_from", ["its own folder", "the system"])
def test_what_a_tool_needs_comes_from_mise_too(source, prox_from):
    """prox runs on a helper from mise, found in a folder with other things, as the real run does.
    An old copy of the helper sits beside the prox that its own shim goes on to."""
    source.cli("prox", "0.6.0")
    text = source.read(".local/bin/prox").replace("#!/bin/sh\n", "#!/bin/sh\nhelper || exit 1\n")
    source.file("system/prox", text, 0o755)
    source.file("system/helper", "#!/bin/sh\necho old helper >&2; exit 1\n", 0o755)
    if prox_from == "the system":
        source.from_mise("prox", state="inactive")
    else:
        source.file(".local/bin/prox", text, 0o755)
    source.tool("helper", "exit 0")
    source.from_mise("helper", "mixed")
    source.file("mixed/notes.txt", "mine\n")
    source.env["PATH"] = ":".join(str(source.path / d) for d in (".local/share/mise/shims", "mixed", "system")) + ":/usr/bin:/bin"
    pre = source.run("--json", "change", "cli:prox").json
    assert pre["left_out"] == [] and [k["skill"] for k in pre["skills"]] == ["prox"]
    assert set(shim_homes(source)) <= {str(source.path)}


def test_a_shim_a_tool_finds_by_itself_installs_nothing(source):
    """One in a folder with other things stays on the path, so mise is told not to."""
    source.tool("prox", 'echo "$MISE_AUTO_INSTALL" > "$(dirname "$0")/../../said"; exit 1')
    source.run("--json", "change", "cli:prox")
    assert source.read("said") == "false\n"


def test_a_rebuilt_cli_from_mise_is_not_an_edit(home):
    """A shim's size and time are mise's, so they can't say whether the CLI behind it changed."""
    home.agents()
    home.cli("prox", "0.6.0", {"prox": "first\n"})
    home.from_mise("prox")
    home.releases(prox="0.6.0")
    real = home.path / "mise/installs/prox/1/bin/prox"
    for text in ("first", "second"):
        home.cli("prox", "0.6.0", {"prox": f"{text}, built again\n"})
        home.from_mise("prox")
        subprocess.run([real, "skill", "install"], env={"HOME": str(home.path), "PATH": "/usr/bin:/bin"}, check=True, capture_output=True)
        home.run("updates")
        assert row(home.status(), "prox")["freshness"] == "current", text


def test_ignoring_a_problem(home):
    home.link(".claude/skills/gone", "/nowhere")
    pid = home.status()["problems"][0]["id"]
    home.run("ignore", pid)
    assert home.status()["problems"][0]["ignored"]
    home.run("ignore", pid, "--undo")
    assert not home.status()["problems"][0]["ignored"]


def test_old_copies_are_cleared_out(machine):
    go(machine, "off", "deploy", "--agent", "codex")
    f = machine.path / ".local/state/aluco/changes/1/change.json"
    f.write_text(json.dumps({**json.loads(f.read_text()), "at": 1_000_000_000}))
    go(machine, "off", "other", "--agent", "codex")
    assert [c["id"] for c in machine.run("--json", "history").json] == ["2"]


@pytest.mark.ssh
def test_changes_on_another_machine(home, server):
    far = server.add("build-box")
    far.skill("deploy")
    home.agents()
    home.skill("deploy")
    home.run("machines", "add", "build-box")
    assert "Nothing changed" in home.run("-m", "build-box", "off", "deploy", "--agent", "codex").out
    assert far.start("deploy", "codex") == "auto"
    assert "aluco -m build-box undo 1" in home.run("-m", "build-box", "off", "deploy", "--agent", "codex", stdin="y\n").out
    assert far.start("deploy", "codex") == "off" and home.start("deploy", "codex") == "auto"
    assert home.run("--json", "-m", "build-box", "history").json[0]["id"] == "1"
    home.run("-m", "build-box", "undo", "--yes")
    assert far.start("deploy", "codex") == "auto"
    home.run("-m", "build-box", "status")
    server.stop()
    assert "try again when it's back" in home.run("-m", "build-box", "off", "deploy", code=1).err


def test_cells_agree_with_their_switches(machine):
    st = machine.status()
    assert cell(st, "other", "codex")["start"] == "auto" and cell(st, "other", "claude")["start"] == "manual"


def test_only_reading(machine):
    """How a test build starts out: everything can be looked at, and nothing changes."""
    machine.file(".config/aluco/config.toml", "read_only = true\n")
    before = skills_and_settings(machine)
    assert "only reads" in machine.run("off", "deploy").out
    assert "only reads" in machine.run("off", "deploy", "--yes", code=1).err
    assert "only reads" in machine.run("--json", "off", "deploy", "--yes", code=1).json["error"]
    pre = machine.run("--json", "off", "deploy").json
    assert pre["read_only"] and pre["edits"]
    machine.run("--json", "off", "deploy", "--apply", pre["id"], code=1)
    assert skills_and_settings(machine) == before
    assert machine.status()["read_only"]
    machine.run("allow-changes")
    machine.run("off", "deploy", "--yes")
    assert machine.start("deploy", "codex") == "off"
