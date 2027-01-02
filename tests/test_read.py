"""What `aluco status` and `aluco problems` say about one machine."""

from __future__ import annotations

import json

from home import AGENTS, cell, problem, row


def test_an_empty_machine(home):
    st = home.status()
    assert st["skills"] == [] and st["problems"] == []
    assert "No skills are installed here yet" in home.run("status").out


def test_every_agent_finds_a_shared_skill(home):
    home.agents()
    home.skill("deploy")
    st = home.status()
    assert [cell(st, "deploy", a)["start"] for a in AGENTS] == ["auto"] * 5
    assert row(st, "deploy")["dir"] == "~/.agents/skills/deploy"
    assert cell(st, "deploy", "claude")["linked"] is True
    assert {a["id"]: a["finds"] for a in st["agents"]} == dict.fromkeys(AGENTS, 1)
    assert st["problems"] == []


def test_a_manual_skill_that_codex_starts_anyway(home):
    home.agents()
    home.skill("release", manual=True)
    st = home.status()
    assert cell(st, "release", "claude")["start"] == "manual"
    codex = cell(st, "release", "codex")
    assert codex["start"] == "auto" and codex["ignores_manual"]
    p = problem(st, "codex-manual")
    assert p["skills"] == ["release"] and p["remedy"]["file"] == "agents/openai.yaml"
    assert "auto!" in home.run("status").out


def test_codex_leaves_it_alone_once_the_file_is_there(home):
    home.agents()
    d = home.skill("release", manual=True)
    (d / "agents").mkdir()
    remedy = None
    (d / "agents/openai.yaml").write_text("policy:\n  allow_implicit_invocation: false\n")
    st = home.status()
    assert cell(st, "release", "codex")["start"] == "manual"
    assert problem(st, "codex-manual") is remedy


def test_each_agents_own_off_switch(home):
    home.agents()
    for s in ["a", "b", "c", "d"]:
        home.skill(s)
    home.file(".claude/settings.json", '{"skillOverrides": {"a": "off"}}')
    home.file(".codex/config.toml", '[[skills.config]]\nname = "b"\nenabled = false\n')
    home.file(".gemini/config/skills.json", '{"exclude": ["c"]}')
    home.file(".grok/config.toml", '[skills]\ndisabled = ["d"]\n')
    st = home.status()
    off = {(k["name"], c["agent"]) for k in st["skills"] for c in k["cells"] if c["start"] == "off"}
    assert off == {("a", "claude"), ("b", "codex"), ("c", "agy"), ("d", "grok")}


def test_a_codex_rule_can_name_a_path(home):
    home.agents()
    d = home.skill("deploy")
    home.file(".codex/config.toml", f'[[skills.config]]\npath = "{d}/SKILL.md"\nenabled = false\n')
    assert home.start("deploy", "codex") == "off"


def test_craze_reads_claudes_folder_until_the_release_that_stops(home):
    home.agents()
    home.skill("old-helper", root=".claude/skills")
    assert home.start("old-helper", "craze") == "missing"
    home.tool("craze", 'echo "craze 0.7.0"')
    assert home.start("old-helper", "craze") == "auto"
    home.tool("craze", 'echo "craze 0.8.0"')
    home.skill("only-craze", root=".craze/skills", link_claude=False)
    st = home.status()
    assert cell(st, "only-craze", "craze")["start"] == "auto"
    assert cell(st, "only-craze", "codex")["start"] == "missing"


def test_a_skill_only_claude_can_find(home):
    home.agents()
    home.skill("old-helper", root=".claude/skills")
    p = problem(home.status(), "missing-")
    assert p["title"] == "Codex, agy and craze can't find old-helper"
    assert p["remedy"]["steps"] == ["share:old-helper"]


def test_agents_that_arent_installed_miss_nothing(home):
    home.agents("claude", "grok")
    home.env["PATH"] = str(home.path / "nothing-here")  # This machine may well have the others.
    home.skill("old-helper", root=".claude/skills")
    assert home.status()["problems"] == []


def test_a_link_to_nothing(home):
    home.agents()
    home.link(".claude/skills/gone", "../../.agents/skills/gone")
    p = problem(home.status(), "broken-")
    assert p["title"] == "gone is a link to nothing"
    assert p["remedy"]["steps"] == ["unlink:~/.claude/skills/gone"]


def test_a_plugin_and_a_link_load_the_same_skill_twice(home):
    home.agents("claude")
    home.skill("craze")
    home.file("plug/skills/craze/SKILL.md", "---\nname: craze\ndescription: From the plugin.\n---\n")
    home.file(".claude/settings.json", '{"enabledPlugins": {"craze@craze": true}}')
    home.file(
        ".claude/plugins/installed_plugins.json",
        json.dumps({"version": 2, "plugins": {"craze@craze": [{"scope": "user", "installPath": str(home.path / "plug"), "version": "1"}]}}),
    )
    st = home.status()
    assert cell(st, "craze", "claude")["twice"]
    p = problem(st, "twice-claude-craze")
    assert p["remedy"]["steps"] == ["unlink:~/.claude/skills/craze"]
    home.file(".claude/settings.json", '{"enabledPlugins": {"craze@craze": false}}')
    assert problem(home.status(), "twice") is None


def test_two_copies_that_dont_match(home):
    home.agents()
    home.skill("prox", body="new\n", link_claude=False)
    home.skill("prox", root=".claude/skills", body="old\n")
    p = problem(home.status(), "copies-prox")
    assert "~/.agents/skills/prox" in p["detail"] and "~/.claude/skills/prox" in p["detail"]


def test_skills_that_write_in_claudes_folder(home):
    home.agents()
    home.skill("gauntlet", body="Save the plan in ~/.claude/plans/ first.\nSkills live in ~/.claude/skills.\n")
    p = problem(home.status(), "claude-folder")
    assert [(x["file"], x["line"]) for x in p["lines"]] == [("~/.agents/skills/gauntlet/SKILL.md", 6)]


def test_a_settings_file_that_isnt_valid(home):
    home.agents()
    home.skill("deploy")
    home.file(".codex/config.toml", "this is not = = toml\n")
    st = home.status()
    codex = next(a for a in st["agents"] if a["id"] == "codex")
    assert "TOML" in codex["trouble"] and not codex["switchable"]
    assert problem(st, "settings-codex")
    assert cell(st, "deploy", "codex")["switchable"] is False


def test_agys_switch_doesnt_reach_its_older_folder(home):
    home.agents()
    home.skill("deploy", root=".gemini/skills")
    home.file(".gemini/config/skills.json", '{"exclude": ["deploy"]}')
    st = home.status()
    assert cell(st, "deploy", "agy")["start"] == "auto"
    assert cell(st, "deploy", "agy")["switchable"] is False
    assert problem(st, "reach-deploy")


def test_omarchys_own_skills_are_left_alone(home):
    home.agents()
    home.skill("omarchy", root=".local/share/omarchy/default/skills", link_claude=False)
    home.link(".claude/skills/omarchy", "../../.local/share/omarchy/default/skills/omarchy")
    st = home.status()
    assert row(st, "omarchy")["installer"] == "omarchy"
    assert row(st, "omarchy")["freshness"] == "elsewhere"
    assert st["problems"] == []


def test_a_header_with_a_stray_colon_still_reads(home):
    home.agents()
    home.skill("deploy", description="Deploys: use it when asked: always", manual=True)
    st = home.status()
    assert row(st, "deploy")["description"] == "Deploys: use it when asked: always"
    assert cell(st, "deploy", "claude")["start"] == "manual"


def test_ignored_problems_stay_out_of_the_count(home):
    home.agents()
    home.skill("release", manual=True)
    home.file(".config/aluco/config.toml", 'ignore = ["codex-manual"]\n')
    assert "0 problems" in home.run("status").out
    assert "No problems found" in home.run("problems").out
    assert "(ignored)" in home.run("problems", "--all").out


def test_a_wrong_root_is_refused(home):
    home.path = home.path / "nowhere"
    assert "nowhere" in home.run("status", code=1).err


def test_trouble_is_json_when_json_was_asked_for(home):
    home.path = home.path / "nowhere"
    assert "nowhere" in home.run("--json", "status", code=1).json["error"]
