"""Against the real npx skills and GitHub, because a stand-in only knows what we believed when we
wrote it. Needs the network, so it runs on its own: `make real`."""

from __future__ import annotations

import json
import os
import subprocess

import pytest

from home import git_hash, row

pytestmark = pytest.mark.network

SOURCE = "vercel-labs/agent-skills"
# One whose folder on GitHub holds a file that npx doesn't install, and one without.
SKILLS = ["vercel-react-best-practices", "web-design-guidelines"]


@pytest.fixture
def real(home):
    home.env |= {k: v for k, v in os.environ.items() if k.lower().endswith("_proxy") or "CERT" in k or "CA_BUNDLE" in k}
    home.env["PATH"] = os.environ["PATH"]
    for d in (".claude", ".codex", ".gemini", ".grok"):
        (home.path / d).mkdir()
    picks = [x for s in SKILLS for x in ("-s", s)]
    env = {**home.environment(), "HOME": str(home.path)}
    subprocess.run(["npx", "-y", "skills", "add", SOURCE, *picks, "-g", "-y", "-a", "claude-code", "-a", "codex"], env=env, cwd=home.path, check=True, capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
    return home


@pytest.mark.timeout(240)
def test_a_fresh_install_is_current_and_an_edit_shows(real):
    st = real.run("--json", "updates").json
    for s in SKILLS:
        assert row(st, s)["freshness"] == "current", row(st, s)["detail"]
        assert row(st, s)["source"] == SOURCE
    f = real.path / ".agents/skills" / SKILLS[0] / "SKILL.md"
    f.write_text(f.read_text() + "\nmine\n")
    assert row(real.status(), SKILLS[0])["freshness"] == "edited"
    assert row(real.status(), SKILLS[1])["freshness"] == "current"


@pytest.mark.timeout(300)
def test_updating_undoing_and_adding(real):
    """An old copy, as npx would have left it, goes to the newest and back."""
    old = real.path / ".agents/skills" / SKILLS[1] / "SKILL.md"
    newest = old.read_text()
    old.write_text("---\nname: web-design-guidelines\ndescription: Old.\n---\nold\n")
    lock = real.path / ".agents/.skill-lock.json"
    text = lock.read_text()
    lock.write_text(text.replace(json.loads(text)["skills"][SKILLS[1]]["skillFolderHash"], git_hash(old.parent)))
    assert row(real.run("--json", "updates").json, SKILLS[1])["freshness"] == "update"
    real.run("update", SKILLS[1], "--yes")
    assert old.read_text() == newest
    assert row(real.status(), SKILLS[1])["freshness"] == "current"
    real.run("undo", "--yes")
    assert "Old." in old.read_text()
    real.run("add", SOURCE, "writing-guidelines", "--yes")
    st = real.status()
    assert row(st, "writing-guidelines")["freshness"] == "current"
    assert {c["agent"]: c["start"] for c in row(st, "writing-guidelines")["cells"]}["codex"] == "auto"
    folders = {p.name for p in real.path.iterdir()}
    assert folders <= {".agents", ".claude", ".codex", ".gemini", ".grok", ".local", ".npm", ".cache", ".config"}, "nothing for agents that aren't here"
