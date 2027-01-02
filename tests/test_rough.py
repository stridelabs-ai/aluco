"""Homes as real machines have them: damaged files, odd names, links everywhere, and a lot of skills.
Whatever is in there, Aluco says what it can and never falls over."""

from __future__ import annotations

import json
import os
import time

import pytest

from home import AGENTS, cell, row

GOOD = "---\nname: good\ndescription: Works.\n---\n\nhi\n"

SKILL_FILES = {
    "empty": b"",
    "no-header": b"# Just text\n",
    "open-header": b"---\nname: open-header\ndescription: never closed\n",
    "not-yaml": b"---\n: : [ {\n\t\tname\n---\nhi\n",
    "list-header": b"---\n- a\n- b\n---\nhi\n",
    "number-name": b"---\nname: 12\ndescription: 3.5\ndisable-model-invocation: 'true'\n---\nhi\n",
    "null-name": b"---\nname:\ndescription: ~\n---\nhi\n",
    "bom": b"\xef\xbb\xbf---\nname: bom\ndescription: Starts with a mark.\ndisable-model-invocation: true\n---\nhi\n",
    "crlf": b"---\r\nname: crlf\r\ndescription: From Windows.\r\ndisable-model-invocation: true\r\n---\r\n\r\nhi\r\n",
    "binary": bytes(range(256)) * 20,
    "not-utf8": b"---\nname: not-utf8\ndescription: caf\xe9\n---\nhi\n",
    "nul": b"---\nname: nul\ndescription: a\x00b\n---\nhi\n",
    "folded": b"---\nname: folded\ndescription: >-\n  One line\n  and another.\n---\nhi\n",
    "anchors": b"---\nname: &n anchors\ndescription: *n\n---\nhi\n",
    "deep": b"---\nname: deep\ndescription: x\nmeta: " + b"[" * 3000 + b"]" * 3000 + b"\n---\nhi\n",
    "long-line": b"---\nname: long-line\ndescription: " + b"long " * 40000 + b"\n---\nhi\n",
}


@pytest.fixture
def rough(home):
    home.agents()
    home.skill("good")
    return home


def times(folder):
    """When each thing was last written, without opening any: a pipe would wait for ever."""
    return {str(p): p.lstat().st_mtime_ns for p in folder.rglob("*") if ".local" not in p.parts}


def both(home):
    """Reading works, in both forms, and writes nothing in the home folder."""
    before = times(home.path)
    home.run("status")
    home.run("problems")
    st = home.status()
    assert times(home.path) == before
    assert row(st, "good")
    return st


def test_every_kind_of_skill_file(rough):
    for name, body in SKILL_FILES.items():
        d = rough.path / ".agents/skills" / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_bytes(body)
        rough.link(f".claude/skills/{name}", f"../../.agents/skills/{name}")
    st = both(rough)
    names = {k["name"] for k in st["skills"]}
    assert set(SKILL_FILES) <= names
    for name in ("bom", "crlf"):
        assert cell(st, name, "claude")["start"] == "manual", name
    assert row(st, "folded")["description"] == "One line and another."


def test_odd_things_where_skills_should_be(rough):
    s = rough.path / ".agents/skills"
    (s / "a-file").write_text("x")
    (s / "no-skill-file").mkdir()
    (s / "folder-as-file/SKILL.md").mkdir(parents=True)
    (s / "pipe").mkdir()
    os.mkfifo(s / "pipe/SKILL.md")
    (s / "pipe-inside").mkdir()
    (s / "pipe-inside/SKILL.md").write_text(GOOD)
    os.mkfifo(s / "pipe-inside/more")
    (s / "itself").symlink_to("itself")
    (s / "a").symlink_to("b")
    (s / "b").symlink_to("a")
    (s / "up").symlink_to("..")
    (s / "good/loop").symlink_to("..")
    (s / "dangling-file").mkdir()
    (s / "dangling-file/SKILL.md").symlink_to("/nowhere/SKILL.md")
    both(rough)


@pytest.mark.parametrize("name", ["with space", "ünïcode-é", "quote'\"d", "$(touch hacked)", "back\\slash", "x" * 200, "UPPER", "dot.ted", "colon:ed", "star*"])
def test_odd_names_can_be_switched_and_put_back(rough, name):
    d = rough.path / ".agents/skills" / name
    d.mkdir()
    (d / "SKILL.md").write_text("---\ndescription: Odd.\n---\nhi\n")
    rough.link(f".claude/skills/{name}", f"../../.agents/skills/{name}")
    st = both(rough)
    assert row(st, name)
    for agent in AGENTS:
        pre = rough.run("--json", "change", f"off:{agent}:{name}").json
        if pre["empty"]:
            assert pre["left_out"][0]["why"], agent
            continue
        done = rough.run("--json", "change", f"off:{agent}:{name}", "--apply", pre["id"]).json
        assert done["results"][0]["ended"] == "done", (agent, done)
        assert rough.start(name, agent) == "off", agent
        assert rough.start("good", agent) == "auto", agent
        rough.run("undo", "--yes")
        assert rough.start(name, agent) == "auto", agent
    assert not list(rough.path.rglob("hacked"))


SETTINGS = {
    ".claude/settings.json": ["", " ", "null", "[]", "{", '{"skillOverrides": null}', '{"skillOverrides": []}', '{"skillOverrides": {"good": 3}}', '\ufeff{"model": "x"}', '{"a": 1,}', "// only a comment\n", '{"skillOverrides": {"good": "off"}, "skillOverrides": {}}', '{"enabledPlugins": 4}', "{}\n{}", '{"a": "' + "x" * 200000 + '"}'],
    ".codex/config.toml": ["", "[", 'skills = "x"', "skills.config = []", "skills = { config = [{ name = 'good', enabled = false }] }", "[skills]\nconfig = 3", "[[skills.config]]", "[[skills.config]]\nname = 3\nenabled = 'no'", 'a = 1\r\nb = 2\r\n', "\ufeffa = 1\n"],
    ".gemini/config/skills.json": ["", "null", '{"exclude": null}', '{"exclude": "good"}', '{"exclude": [3, null, "good"]}', '{"exclude": {}}'],
    ".grok/config.toml": ["", "skills = 3", "skills.disabled = ['good']", "[skills]\ndisabled = 'good'", "skills = { disabled = [] }", "[skills]\ndisabled = [1, 2]"],
    ".craze/config.toml": ["", "skills = 3", "[skills]\noverrides = 3", "skills.overrides.good = 'off'", "skills = { overrides = { good = 'off' } }", "[skills.overrides]\ngood = 3\nGOOD = 'off'"],
}


@pytest.mark.parametrize("file, text", [(f, t) for f, ts in SETTINGS.items() for t in ts], ids=lambda x: x[:24].encode("unicode_escape").decode().replace("/", "_"))
def test_settings_in_any_state(rough, file, text):
    """Switching either works and can be undone, or says why not and leaves the file alone."""
    agent = {".claude": "claude", ".codex": "codex", ".gemini": "agy", ".grok": "grok", ".craze": "craze"}[file.split("/")[0]]
    p = rough.file(file, text)
    before = p.read_bytes()
    st = both(rough)
    start = cell(st, "good", agent)["start"]
    way = "on" if start == "off" else "off"
    pre = rough.run("--json", "change", f"{way}:{agent}:good").json
    assert p.read_bytes() == before
    if pre["empty"]:
        assert pre["left_out"][0]["why"]
        return
    done = rough.run("--json", "change", f"{way}:{agent}:good", "--apply", pre["id"]).json
    assert done["results"][0]["ended"] == "done", done
    assert (rough.start("good", agent) == "off") == (way == "off"), p.read_text()
    rough.run("undo", "--yes")
    assert p.read_bytes() == before


@pytest.mark.parametrize("text", ["", "{", "null", "[]", '{"version": 99, "skills": {}}', '{"version": 3}', '{"version": 3, "skills": []}', '{"version": 3, "skills": {"good": null}}', '{"version": 3, "skills": {"good": {}}}', '{"version": 3, "skills": {"gone": {"source": "a/b", "sourceType": "github", "skillFolderHash": "x"}}}', '{"version": 3, "skills": {"good": {"source": 3, "skillFolderHash": []}}}'])
def test_npx_records_in_any_state(rough, text):
    rough.file(".agents/.skill-lock.json", text)
    rough.npx()
    both(rough)
    rough.run("updates")


@pytest.mark.parametrize("text", ["", "{", "null", "[]", '{"at": "x"}', '{"pristine": [{}], "npx": [null]}', "\x00\x01"])
def test_its_own_notes_in_any_state(rough, text):
    rough.run("off", "good", "--yes")
    for name in ("checked.json", "changes/1/change.json", "changes/zzz/change.json", "changes/2"):
        rough.file(f".local/state/aluco/{name}", text)
    both(rough)
    rough.run("history")
    rough.run("updates")
    done = rough.run("on", "good", "--yes")
    assert "Done" in done.out
    rough.run("undo", "--yes")


@pytest.mark.parametrize("name", ["-rf", "a\nb", "..", "a/b", ""])
def test_names_that_cannot_be_used_are_refused(rough, name):
    assert rough.run("--json", "change", f"off:claude:{name}", code=2).json["error"]
    rough.run("off", "--yes", "--", name, code=1)
    assert row(rough.status(), "good")


@pytest.mark.parametrize("text, says", [
    ("[", "line 1"), ("mine = 3", "mine needs a list"), ('mine = [1, 2]', "mine needs a list"),
    ('ignore = "x"', "ignore needs a list"), ("machine = 3", "double brackets"), ("[machine]\nname = 'x'", "double brackets"),
    ("[[machine]]\n", "no name"), ("read_only = 'yes'", "true or false"), ("cli = 4", "its own part"),
    ("[cli.prox]\nrepo = 3", "needs a repo"), ("[cli.prox]\nrepo = 'a/b'\nread_only = true", "before [cli.prox]"),
    ("[[machine]]\nname = 'x'\nmine = ['a']", "before [[machine]]"), ("\ufeffmine = ['a']", "line 1"),
])
def test_a_mistake_in_its_own_settings_is_said(rough, text, says):
    rough.file(".config/aluco/config.toml", text)
    for verb in (["status"], ["problems"], ["off", "good", "--yes"]):
        r = rough.run(*verb, code=1)
        assert "~/.config/aluco/config.toml" in r.err and says in r.err, r.err


def test_its_own_settings_can_hold_what_a_newer_one_adds(rough):
    rough.file(".config/aluco/config.toml", 'later = "x"\n[more]\na = 1\n')
    rough.run("status")


def test_read_only_can_be_set_under_other_settings(rough):
    """The line goes above `[cli.prox]`. Below it, it would be about prox."""
    rough.file(".config/aluco/config.toml", "[cli.prox]\nrepo = 'a/b'\n\n[[machine]]\nname = 'x'\n")
    rough.run("allow-changes", "--stop")
    assert "only reads" in rough.run("off", "good", "--yes", code=1).err
    assert rough.start("good", "claude") == "auto"


def test_a_skill_with_something_huge_inside(rough):
    """It's listed fast, and nothing is claimed about files that weren't all read."""
    rough.npx_record(good="charliek/agent-skills")
    d = rough.path / ".agents/skills/good"
    with open(d / "model.bin", "wb") as f:
        f.truncate(3_000_000_000)
    for i in range(50):
        (d / f"packages/{i}").mkdir(parents=True)
        for j in range(100):
            (d / f"packages/{i}/{j}.js").write_bytes(b"x" * 2000)
    began = time.monotonic()
    st = both(rough)
    assert time.monotonic() - began < 6
    assert row(st, "good")["freshness"] == "unchecked"
    print_was = row(st, "good")["print"]
    with open(d / "model.bin", "ab") as f:
        f.truncate(3_000_000_001)
    assert row(rough.status(), "good")["print"] != print_was


def test_a_server_tagged_by_date_is_not_a_release(rough):
    """parcel's repo has both: `v0.3.0` for the CLI, and `v2027.01.01` for its server."""
    rough.skill("parcel", cli=("parcel", "0.3.0"))
    rough.cli("parcel", "0.3.0")
    lines = "\\n".join(f"{'0' * 40}\\trefs/tags/{t}" for t in ("v0.2.3", "v0.3.0", "v2027.01.01"))
    rough.tool("git", f'case " $* " in *" ls-remote "*) printf "{lines}\\n";; *) exec /usr/bin/git "$@";; esac')
    rough.run("updates")
    parcel = next(c for c in rough.status()["installers"]["clis"] if c["name"] == "parcel")
    assert (parcel["newest"], parcel["state"]) == ("0.3.0", "current"), parcel


def test_a_lot_of_skills(rough):
    for i in range(600):
        rough.skill(f"skill-{i:03}", body="line\n" * 200)
    rough.npx_record(**{f"skill_{i:03}": "charliek/agent-skills" for i in range(600)})
    began = time.monotonic()
    st = rough.status()
    took = time.monotonic() - began
    assert len(st["skills"]) == 601
    assert took < 3, f"{took:.1f} seconds"
    began = time.monotonic()
    pre = rough.run("--json", "change", *(f"off:{a}:skill-{i:03}" for i in range(600) for a in AGENTS)).json
    assert time.monotonic() - began < 15
    assert len(pre["edits"]) == 5
