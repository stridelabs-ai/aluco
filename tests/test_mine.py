"""`aluco mine`: whose skills count as yours."""

from __future__ import annotations

import tomllib

import pytest

CONFIG = ".config/aluco/config.toml"


@pytest.fixture
def both(home):
    """A skill from each of two owners."""
    home.agents()
    for name in ("gauntlet", "shed"):
        home.skill(name)
    home.npx_record(gauntlet="charliek/agent-skills", shed="someone/shed")
    return home


def third_party(home) -> list[str]:
    return [k["name"] for k in home.status()["skills"] if k["third_party"]]


def test_saying_whose_skills_are_yours(both):
    assert "aluco mine add OWNER" in both.run("mine").out
    assert third_party(both) == ["gauntlet", "shed"]
    assert "count as yours" in both.run("mine", "add", "charliek").out
    assert third_party(both) == ["shed"]
    both.run("mine", "add", "someone", "an-org")
    assert third_party(both) == []
    assert both.run("mine").out.split() == ["charliek", "someone", "an-org"]
    assert both.run("--json", "mine").json == ["charliek", "someone", "an-org"]
    both.run("mine", "remove", "charliek", "an-org")
    assert third_party(both) == ["gauntlet"]


def test_it_goes_above_other_parts_and_keeps_the_rest(both):
    """Below `[[machine]]` it would be about that machine, which is how people got it wrong."""
    was = "# my machines\n[[machine]]\nname = \"one\" # the first\nssh = \"one\"\n"
    f = both.file(CONFIG, was)
    both.run("mine", "add", "charliek")
    assert tomllib.loads(f.read_text()) == {"mine": ["charliek"], "machine": [{"name": "one", "ssh": "one"}]}
    for line in was.splitlines():
        assert line in f.read_text().splitlines()
    f.write_text("# whose\nmine = [\"charliek\"] # me\n\n[cli.prox]\nrepo = \"a/b\"\n")
    both.run("mine", "add", "someone")
    assert f.read_text() == "# whose\nmine = [\"charliek\", \"someone\"] # me\n\n[cli.prox]\nrepo = \"a/b\"\n"


def test_capitals_make_no_difference(both):
    both.run("mine", "add", "CharlieK")
    assert third_party(both) == ["shed"]
    both.run("mine", "add", "charliek")
    assert both.run("--json", "mine").json == ["CharlieK"]
    both.run("mine", "remove", "charliek")
    assert both.run("--json", "mine").json == []


@pytest.mark.parametrize("name", ["charliek/agent-skills", "https://github.com/charliek", "@charliek", "two words", ""])
def test_what_is_not_an_owner_is_refused_and_nothing_is_written(both, name):
    assert "before the slash" in both.run("mine", "add", "someone", name, code=1).err
    assert not (both.path / CONFIG).exists()


def test_what_it_cannot_do_is_said(both):
    assert "add or remove" in both.run("mine", "charliek", code=2).err
    assert "aluco mine add your-name" in both.run("mine", "add", code=2).err
    assert "isn't on your list" in both.run("mine", "remove", "charliek", code=1).err
    f = both.file(CONFIG, "[[machine]]\nname = 'x'\nmine = ['charliek']\n")
    was = f.read_text()
    assert "Move it to the top of the file" in both.run("mine", "add", "charliek", code=1).err
    assert f.read_text() == was
