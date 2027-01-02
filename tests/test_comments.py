"""What a person wrote in a settings file stays, wherever it is. Each file Aluco edits gets notes in
every place, and notes added after Aluco's own lines."""

from __future__ import annotations

import pytest

FILES = {
    "claude": (".claude/settings.json", [
        '// top\n{\n  // before\n  "model": "opus", // beside\n  "skillOverrides": {\n    // first\n    "deploy": "off",\n    // middle\n    "other": "user-invocable-only"\n    // last\n  }\n  // end\n}\n// after\n',
        '{\n  "skillOverrides": {\n    // only\n    "deploy": "off"\n    // below\n  }\n}\n// after\n',
        '{\n  /* a\n     block */\n  "skillOverrides": { "other": "off", /* in */ "deploy": "off" }\n}\n',
    ]),
    "codex": (".codex/config.toml", [
        '# top\nmodel = "x" # beside\n\n# about the rule\n[[skills.config]]\n# inside\nname = "deploy"\nenabled = false\n# below\n',
        '[[skills.config]]\nname = "deploy"\nenabled = false\n\n# between\n\n[[skills.config]]\nname = "other"\nenabled = false\n# after\n\n# the end',
        '[[skills.config]]\nname = "other"\nenabled = false\n\n# mine\n[[skills.config]]\nname = "deploy"\n# why\nenabled = false\n# below\n\n[tools]\nweb = true\n# after\n',
        '[[skills.config]]\nname = "deploy"\nenabled = false\n[[skills.config]]\nname = "deploy"\nenabled = false\n# after\n',
        '[[skills.config]]\r\nname = "deploy"\r\nenabled = false\r\n# after\r\n',
    ]),
    "agy": (".gemini/config/skills.json", [
        '// top\n{\n  "exclude": [\n    // first\n    "deploy",\n    // middle\n    "other"\n    // last\n  ]\n}\n// after\n',
        '{ "exclude": [ /* in */ "deploy" ] }\n',
    ]),
    "grok": (".grok/config.toml", [
        '# top\n[skills]\n# before\ndisabled = [\n  # first\n  "deploy",\n  # middle\n  "other", # beside\n  # last\n]\n# after\n',
        '[skills]\ndisabled = ["deploy"] # beside\n# after\n',
        '[skills]\ndisabled = [\n  "other", # beside\n  "deploy",\n  # last\n]\n',
    ]),
    "craze": (".craze/config.toml", [
        '# top\n[skills.overrides]\n# before\ndeploy = "off"\n# below\nother = "manual" # beside\n# after\n',
        '[skills.overrides]\n# only\ndeploy = "off"\n# below\n\n# the end\n',
        'theme = "dark"\n\n[skills.overrides]\nother = "off" # beside\n"user:deploy" = "off"\ndeploy = "off"\n# after\n\n[more]\na = 1 # last\n',
    ]),
}
CASES = [(a, f, t) for a, (f, ts) in FILES.items() for t in ts]


def notes(text: str) -> list[str]:
    """The notes in a file, by their own words."""
    import re

    return re.findall(r"(?:#|//|/\*)\s*([a-z][a-z ]*[a-z])", text)


@pytest.fixture
def machine(home):
    home.agents()
    home.skill("deploy")
    home.skill("other")
    return home


@pytest.mark.parametrize("agent, file, text", CASES, ids=[f"{a}-{i}" for i, (a, _, _) in enumerate(CASES)])
def test_switching_keeps_every_note(machine, agent, file, text):
    f = machine.file(file, "")
    f.write_bytes(text.encode())
    assert machine.start("deploy", agent) == "off"
    other = machine.start("other", agent)
    machine.run("on", "deploy", "--agent", agent, "--yes")
    now = f.read_bytes().decode()
    assert notes(now) == notes(text), now
    assert machine.start("deploy", agent) == "auto" and machine.start("other", agent) == other
    machine.run("off", "deploy", "--agent", agent, "--yes")
    assert notes(f.read_bytes().decode()) == notes(text)
    assert machine.start("deploy", agent) == "off" and machine.start("other", agent) == other


@pytest.mark.parametrize("agent", FILES)
@pytest.mark.parametrize("way", ["undo", "on"])
def test_a_note_added_after_aluco_stays(machine, agent, way):
    f = machine.path / FILES[agent][0]
    machine.run("off", "deploy", "--agent", agent, "--yes")
    mark = "//" if f.suffix == ".json" else "#"
    f.write_text(f"{mark} above\n" + f.read_text() + f"{mark} my note\n")
    machine.run(*(["undo"] if way == "undo" else ["on", "deploy", "--agent", agent]), "--yes")
    assert notes(f.read_text()) == ["above", "my note"], f.read_text()
    assert machine.start("deploy", agent) == "auto"


def test_alucos_own_settings_keep_notes(home):
    home.agents()
    f = home.file(".config/aluco/config.toml", '# top\n[[machine]]\n# first box\nname = "one"\nssh = "one"\n\n# second box\n[[machine]]\nname = "two"\nssh = "two"\n# the end\n')
    was = notes(f.read_text())
    home.run("machines", "remove", "two")
    assert notes(f.read_text()) == was, f.read_text()
    home.run("machines", "remove", "one")
    assert notes(f.read_text()) == was, f.read_text()
    home.run("allow-changes", "--stop")
    home.run("allow-changes")
    assert notes(f.read_text()) == was, f.read_text()
