from __future__ import annotations

from pathlib import Path

import pytest

from home import ALUCO, Home, snapshot

TEMPTING = {
    ".claude/settings.json": '{"skillOverrides": {"real": "off"}}\n',
    ".claude/skills/real/SKILL.md": "---\nname: real\ndescription: From the real home.\n---\n",
    ".agents/skills/real/SKILL.md": "---\nname: real\ndescription: From the real home.\n---\n",
    ".agents/.skill-lock.json": '{"version": 3, "skills": {}}\n',
    ".codex/config.toml": "# mine\n",
    ".gemini/config/skills.json": "{}\n",
    ".grok/config.toml": "# mine\n",
    ".ssh/config": "Host *\n  User real\n",
    ".config/aluco/config.toml": 'mine = ["real"]\n',
}


@pytest.fixture(scope="session", autouse=True)
def built():
    if not ALUCO.exists():
        pytest.exit(f"{ALUCO} isn't built. Run: make build", 2)


@pytest.fixture
def home(tmp_path: Path):
    """A throwaway machine. Afterwards, fails the test if anything reached the other home."""
    bait = tmp_path / "real-home"
    for name, text in TEMPTING.items():
        f = bait / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)
    path = tmp_path / "home"
    path.mkdir()
    before = snapshot(bait)
    yield Home(path=path, bait=bait)
    assert snapshot(bait) == before, "something outside --root changed"


@pytest.fixture
def server(home, tmp_path):
    from server import SSHD, Server

    if not SSHD:
        pytest.skip("needs sshd")
    s = Server(tmp_path / "ssh", home)
    yield s
    s.close()
