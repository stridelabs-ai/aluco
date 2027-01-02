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


def cli(home, name: str) -> dict:
    return next(c for c in home.status()["installers"]["clis"] if c["name"] == name)


def test_a_cli_is_yours_when_its_repo_is(home):
    """Those that Aluco knows from the start too: they aren't everyone's own."""
    home.agents()
    home.cli("prox", "0.6.0")
    home.cli("mytool", "1.4.0")
    home.file(CONFIG, '[cli.mytool]\nrepo = "an-org/mytool"\n')
    for name in ("prox", "mytool"):
        assert "third-party, so read it first" in home.run("add", "--cli", name).out
        home.run("add", "--cli", name, "--yes")
    assert third_party(home) == ["mytool", "prox"]
    home.run("mine", "add", "charliek")
    assert third_party(home) == ["mytool"]
    assert cli(home, "mytool")["third_party"] and not cli(home, "prox")["third_party"]
    home.run("mine", "add", "an-org")
    assert third_party(home) == []
    home.cli("mytool", "1.5.0")
    assert "third-party" not in home.run("update", "mytool").out


def test_an_update_from_someone_elses_cli_says_so(home):
    home.agents()
    home.cli("prox", "0.6.0")
    home.skill("prox", cli=("prox", "0.5.0"))
    home.releases(prox="0.6.0")
    assert "third-party, so read it first" in home.run("updates").out
    assert "third-party, so read it first" in home.run("update", "prox").out
    home.run("mine", "add", "charliek")
    assert "third-party" not in home.run("updates", "--last").out


@pytest.mark.parametrize("name", ["mytool", "my.tool"])
def test_the_lines_for_a_cli_it_does_not_know_can_be_pasted(home, name):
    home.agents()
    home.cli(name, "1.4.0")
    f = home.file(CONFIG, '[[machine]]\nname = "one"\n')
    why = home.run("--json", "add", "--cli", name).json["left_out"][0]["why"]
    assert "~/.config/aluco/config.toml" in why
    shown = home.run("add", "--cli", name).out
    lines = [x.strip() for x in shown.splitlines() if x.strip().startswith(("[cli.", "repo ="))]
    assert len(lines) == 2, shown
    home.skill(name, cli=(name, "1.4.0"))
    home.run("updates")
    assert lines[0] in cli(home, name)["detail"]
    f.write_text(f.read_text() + "\n".join(lines).replace("OWNER/REPO", "an-org/tool") + "\n")
    assert "doesn't know" not in home.run("add", "--cli", name, "--yes").out
    home.run("updates")
    assert "doesn't know" not in cli(home, name)["detail"]
