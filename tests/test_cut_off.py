"""Aluco killed in the middle of a change, at every step that touches the disk. Whatever it left,
the next run reads it, says so, and undo brings back every byte."""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from home import snapshot

pytestmark = pytest.mark.skipif(not shutil.which("strace"), reason="needs strace to stop it at an exact step")

STEPS = ("rename", "renameat", "renameat2", "unlink", "unlinkat", "mkdir", "mkdirat", "symlink", "symlinkat", "link", "linkat", "fchmod", "fsync", "rmdir")
# These happen by the dozen while a change is tried out somewhere else first, so not each is cut.
SKIP = {"mkdir": 6, "unlinkat": 4}


def files(home):
    """Every file and link in the home folder, without Aluco's own notes and the times."""
    return {
        k: v[:2] + v[3:] if v[0] == "file" else v
        for k, v in snapshot(home.path).items()
        if v[0] != "dir" and not k.startswith((".local", ".npm"))
    }


def cut(home, step: str, at: int, *args: str) -> bool:
    """Runs the command and kills it at its `at`th `step`. False when it got to the end."""
    r = subprocess.run(
        ["strace", "-qq", "-o", "/dev/null", "-e", f"trace={step}", "-e", f"inject={step}:signal=KILL:when={at}", *home.command(*args)],
        env=home.environment(), cwd=home.bait, capture_output=True, text=True, timeout=50, input="",
    )
    return r.returncode != 0


def every_cut(home, step: str, *args):
    """Cuts the command short at each `step` in turn, always from the same home folder. Yields after
    each cut, with the home folder as the cut left it."""
    kept = home.path.with_name("kept")
    shutil.copytree(home.path, kept, symlinks=True)
    at = 1
    while cut(home, step, at, *args):
        yield f"{step} {at}"
        shutil.rmtree(home.path)
        shutil.copytree(kept, home.path, symlinks=True)
        at += SKIP.get(step, 1)
    assert at > 3 or step != "renameat", "nothing was cut"


def begun(home, count: int) -> bool:
    return len(home.run("--json", "history").json) > count


@pytest.fixture
def ready(home):
    home.agents()
    for s in ("gauntlet", "other"):
        home.skill(s, body="old\n")
    home.file(".codex/config.toml", 'model = "x" # mine\n', 0o644)
    home.file(".claude/settings.json", '{\n  "model": "opus"\n}\n', 0o644)
    home.npx_record(gauntlet="charliek/agent-skills")
    home.release("charliek/agent-skills", "gauntlet", "new\n")
    home.npx(gauntlet="outdated")
    home.cli("prox", "0.6.0")
    home.releases(prox="0.6.0")
    home.skill("prox", body="Use prox 0.5.1.\n", cli=("prox", "0.5.1"))
    return home


def check_cuts(home, step, *args):
    before = files(home)
    for where in every_cut(home, step, *args):
        home.run("status")
        if begun(home, 0):
            home.run("undo", "--yes")
        assert leftovers(home) == [] and files(home) == before, where
        # And it isn't stuck: the same change goes through now.
        assert "Done" in home.run(*args).out, where


def leftovers(home):
    return [str(p) for p in home.path.rglob(".*") if ".aluco-" in p.name or ".blood-tmp-" in p.name and ".local" not in p.parts]


@pytest.mark.parametrize("step", STEPS)
def test_switching_cut_off(ready, step):
    check_cuts(ready, step, "off", "gauntlet", "--yes")


@pytest.mark.parametrize("step", STEPS)
def test_updating_cut_off(ready, step):
    ready.run("updates")
    check_cuts(ready, step, "update", "--all", "--yes")


@pytest.mark.parametrize("step", STEPS)
def test_adding_cut_off(ready, step):
    ready.release("charliek/agent-skills", "fresh", "new\n")
    check_cuts(ready, step, "add", "charliek/agent-skills", "fresh", "--yes")


@pytest.mark.parametrize("step", STEPS)
def test_undoing_cut_off(ready, step):
    """Undoing again finishes it."""
    before = files(ready)
    ready.run("updates")
    ready.run("update", "--all", "--yes")
    for where in every_cut(ready, step, "undo", "--yes"):
        ready.run("status")
        if not ready.run("--json", "history").json[-1]["over"]:
            ready.run("undo", "--yes")
        assert leftovers(ready) == [] and files(ready) == before, where


def test_a_change_that_was_stopped_is_said(ready):
    ready.run("off", "other", "--yes")
    assert any(stopped_half_way(ready, n) for n in range(1, 15))
    assert "not finished" in ready.run("history").out
    note = ready.path / ".local/state/aluco/changes/2/change.json"
    change = json.loads(note.read_text())
    change["at"] -= 3600
    note.write_text(json.dumps(change))
    told = [p for p in ready.status()["problems"] if p["id"] == "cut-off-2"]
    assert told and "gauntlet" in told[0]["title"] and "aluco undo 2" in told[0]["detail"]
    ready.run("undo", "--yes")
    assert ready.status()["problems"] == []
    assert ready.start("gauntlet", "claude") == "auto" and ready.start("other", "claude") == "off"


def test_one_that_did_nothing_gets_out_of_the_way(ready):
    ready.run("off", "other", "--yes")
    assert any(stopped_before_anything(ready, n) for n in range(1, 15))
    assert "Nothing left to undo" in ready.run("undo", "--yes").out
    assert leftovers(ready) == []
    ready.run("undo", "--yes")
    assert ready.start("other", "claude") == "auto"


def stopped_before_anything(home, at: int) -> bool:
    """Cuts at the `at`th rename, until that's the first settings file."""
    return cut_second(home, at) == set()


def stopped_half_way(home, at: int) -> bool:
    changed = cut_second(home, at)
    if changed == set():
        shutil.rmtree(home.path / ".local/state/aluco/changes/2")
    return bool(changed)


def cut_second(home, at: int) -> set[str] | None:
    """Cuts a second change, unless there is one. Gives the files it changed if it began."""
    note = home.path / ".local/state/aluco/changes/2/change.json"
    if note.exists():
        return None
    before = files(home)
    assert cut(home, "renameat", at, "off", "gauntlet", "--yes")
    return {k for k, v in files(home).items() if before.get(k) != v and ".blood-tmp-" not in k} if note.exists() else None


def test_undoing_an_undo_makes_it_undoable_again(ready):
    """One skill of several is taken back, then that is, then all of it by number."""
    before = files(ready)
    ready.run("updates")
    ready.run("update", "--all", "--yes")
    after = files(ready)
    ready.run("undo", "1", "gauntlet", "--yes")
    ready.run("undo", "2", "--yes")
    assert files(ready) == after
    ready.run("undo", "1", "--yes")
    assert files(ready) == before
    ready.run("undo", "4", "--yes")
    assert files(ready) == after
    ready.run("undo", "--yes")
    assert files(ready) == before
