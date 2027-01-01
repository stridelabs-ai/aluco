"""Against real CLIs that follow the `cli-skills` convention: what Aluco says about their skills has
to be what they say themselves with `skill status`. Put built ones in a folder and name it:

    ALUCO_CLIS=~/built make functional ARGS='-k real_clis'
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from home import cell, row

FOLDER = Path(os.environ.get("ALUCO_CLIS", "/nowhere"))
# The command, and the repo Aluco asks for its newest version.
CLIS = {"craze": "craze", "parcel": "parcel", "prox": "prox", "strix": "strix", "codelens": "codelens", "roostctl": "roost"}


@pytest.fixture(params=CLIS)
def cli(request, home):
    if not (FOLDER / request.param).exists():
        pytest.skip(f"no {request.param} in ALUCO_CLIS")
    home.agents("claude", "codex", "agy", "grok")
    home.file(".claude/settings.json", "{}\n")
    (home.path / ".local/bin" / request.param).symlink_to(FOLDER / request.param)
    return Cli(home, request.param)


class Cli:
    def __init__(self, home, name):
        self.home, self.name = home, name
        self.run("install")
        said = self.status()
        self.version = said["version"]
        self.skills = [s["skill"] for s in said["skills"]]
        home.releases(**{CLIS[name]: self.version})

    def run(self, *args: str) -> str:
        env = {**self.home.environment(), "HOME": str(self.home.path)}
        return subprocess.run([self.home.path / ".local/bin" / self.name, "skill", *args], env=env, cwd=self.home.path, check=True, capture_output=True, text=True, timeout=30).stdout

    def status(self) -> dict:
        return json.loads(self.run("status", "--json"))

    def folder(self, skill: str) -> Path:
        return self.home.path / ".agents/skills" / skill

    def agree(self) -> list[str]:
        """Aluco's word for each skill, once it's known to mean what the CLI says."""
        aluco = self.home.run("--json", "updates").json
        out = []
        for s in self.status()["skills"]:
            have = row(aluco, s["skill"])
            # An old copy can't tell an edit from another version, and then says null.
            want = "edited" if s["edited"] else "behind_cli" if s["outdated"] else "current"
            assert have["freshness"] == want, (s, have["detail"])
            assert have["source"] == self.name and have["written_by"] == s["installed_version"]
            out.append(want)
        return out

    def age(self, skill: str, version: str, fingerprint: bool) -> None:
        """Makes a copy look as if an older version, with other files, had written it."""
        d = self.folder(skill)
        mark = d / f".{self.name}-managed"
        with (d / "SKILL.md").open("a") as f:
            f.write("\nAn older line.\n")
        number = subprocess.run(
            f"find . -type f ! -path './{mark.name}' ! -name .DS_Store -printf '%P\n' | LC_ALL=C sort | xargs -d '\n' sha256sum -- | sha256sum",
            shell=True, cwd=d, check=True, capture_output=True, text=True,
        ).stdout.split()[0]
        # roostctl lists its files between the first and the last line.
        between = [x for x in mark.read_text().splitlines()[1:] if not x.startswith("files sha256 (")]
        last = [f"files sha256 ({number})"] if fingerprint else []
        mark.write_text("\n".join([f"managed by {self.name} skill install ({version})", *between, *last]) + "\n")


def test_a_fresh_copy_and_an_edited_one(cli):
    assert set(cli.agree()) == {"current"}
    for a in ("claude", "codex", "agy", "grok"):
        assert cell(cli.home.status(), cli.skills[0], a)["start"] in ("auto", "manual")
    extra = cli.folder(cli.skills[0]) / "references/mine.md"
    extra.parent.mkdir(exist_ok=True)
    extra.write_text("mine\n")
    assert "edited" in cli.agree()
    # roostctl won't touch a folder with a file it didn't write, unless it's told to.
    done = cli.home.run("--json", "update", cli.skills[0], "--yes").json
    assert {r["ended"] for r in done["results"]} == {"done"}, done
    assert set(cli.agree()) == {"current"} and not extra.exists()
    cli.home.run("undo", "--yes")
    assert extra.read_text() == "mine\n" and "edited" in cli.agree()


@pytest.mark.parametrize("fingerprint", [True, False])
def test_an_older_copy_updates(cli, fingerprint):
    for s in cli.skills:
        cli.age(s, "0.0.1", fingerprint)
    assert set(cli.agree()) == {"behind_cli"}
    done = cli.home.run("--json", "update", cli.skills[0], "--yes").json
    assert {r["ended"] for r in done["results"]} == {"done"}, done
    assert set(cli.agree()) == {"current"}
    cli.home.run("undo", "--yes")
    assert set(cli.agree()) == {"behind_cli"}


def test_the_same_version_with_other_files(cli):
    for s in cli.skills:
        cli.age(s, cli.version, True)
    assert set(cli.agree()) == {"behind_cli"}


def test_an_update_keeps_claudes_link_as_it_is(cli):
    skill = cli.skills[0]
    for s in cli.skills:
        cli.age(s, "0.0.1", True)
        (cli.home.path / ".claude/skills" / s).unlink()
    cli.home.run("update", skill, "--yes")
    assert set(cli.agree()) == {"current"}
    assert not (cli.home.path / ".claude/skills" / skill).is_symlink()


def test_a_skill_the_cli_removed_is_gone(cli):
    cli.run("uninstall")
    st = cli.home.run("--json", "updates").json
    assert not [k for k in st["skills"] if k["name"] in cli.skills]
    assert not [p for p in st["problems"] if p["id"].startswith("broken-")]
