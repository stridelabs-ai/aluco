"""What `aluco updates` finds, with stand-ins for git, npx and the CLIs."""

from __future__ import annotations

from home import row


def check(home):
    return home.run("--json", "updates").json


def test_a_skill_that_matches_its_cli(home):
    home.cli("prox", "0.5.1")
    home.releases(prox="0.5.1")
    home.skill("prox", body="Use prox 0.5.1.\n", cli=("prox", "0.5.1"))
    st = check(home)
    assert row(st, "prox")["freshness"] == "current"
    assert st["installers"]["clis"][0]["state"] == "current"
    assert st["checked_at"] > 0


def test_a_skill_older_than_its_cli(home):
    home.cli("parcel", "0.3.0")
    home.releases(parcel="0.3.0")
    home.skill("parcel", cli=("parcel", "0.2.2"))
    k = row(check(home), "parcel")
    assert k["freshness"] == "behind_cli" and k["runs"] == "parcel skill install"
    assert k["detail"] == "Written by 0.2.2, and parcel is now 0.3.0"


def test_a_cli_that_is_itself_behind(home):
    home.cli("prox", "0.5.0")
    home.releases(prox="0.5.1")
    home.skill("prox", body="Use prox 0.5.0.\n", cli=("prox", "0.5.0"))
    st = check(home)
    assert row(st, "prox")["freshness"] == "cli_behind"
    assert st["installers"]["clis"][0]["newest"] == "0.5.1"
    assert "The CLI itself is behind" in home.run("updates", "--last").out


def test_edits_to_a_clis_skill_are_noticed(home):
    home.cli("roostctl", "0.2.2")
    home.releases(roost="0.2.2")
    home.skill("roostctl", body="Use roostctl 0.2.2.\nAnd my own line.\n", cli=("roostctl", "0.2.2"))
    k = row(check(home), "roostctl")
    assert k["freshness"] == "edited"
    assert not list((home.path / ".local/state/aluco").glob("trial-*")), "a trial home was left behind"


def test_npx_skills(home):
    for s in ["gauntlet", "shed", "find-skills", "notes", "edited"]:
        home.skill(s)
    home.npx_record(gauntlet="charliek/agent-skills", shed="charliek/shed", find_skills="vercel-labs/skills", notes="/work/notes", edited="charliek/agent-skills")
    home.file(".agents/skills/edited/SKILL.md", "---\nname: edited\n---\nmine now\n")
    home.npx(gauntlet="outdated", shed="up_to_date", find_skills="failed", edited="up_to_date")
    home.file(".config/aluco/config.toml", 'mine = ["charliek"]\n')
    st = check(home)
    assert {k["name"]: k["freshness"] for k in st["skills"]} == {
        "gauntlet": "update", "shed": "current", "find-skills": "failed", "notes": "local", "edited": "edited",
    }
    assert row(st, "gauntlet")["third_party"] is False
    assert row(st, "find-skills")["third_party"] is True
    assert "GitHub didn't answer" in row(st, "find-skills")["detail"]
    sources = {s["source"]: (s["updates"], s["failed"]) for s in st["installers"]["npx"]}
    assert sources["charliek/agent-skills"] == (1, 0) and sources["vercel-labs/skills"] == (0, 1)


def test_a_check_is_remembered_until_the_skill_changes(home):
    home.skill("gauntlet")
    home.npx_record(gauntlet="charliek/agent-skills")
    home.npx(gauntlet="outdated")
    check(home)
    assert row(home.status(), "gauntlet")["freshness"] == "update"
    home.skill("gauntlet", body="The new one.\n", link_claude=False)
    home.npx_record(gauntlet="charliek/agent-skills")
    assert row(home.status(), "gauntlet")["freshness"] == "unchecked"


def test_npx_missing_or_broken_says_so(home):
    home.skill("gauntlet")
    home.npx_record(gauntlet="charliek/agent-skills")
    home.tool("npx", 'echo "npm error network" >&2; exit 1')
    k = row(check(home), "gauntlet")
    assert k["freshness"] == "failed" and "npm error network" in k["detail"]


def test_a_cli_nobody_knows(home):
    home.cli("mystery", "1.0.0")
    home.releases()
    home.skill("mystery", body="Use mystery 1.0.0.\n", cli=("mystery", "1.0.0"))
    k = row(check(home), "mystery")
    assert k["freshness"] == "failed" and "doesn't know where mystery is released" in k["detail"]


def test_a_cli_that_isnt_here(home):
    home.releases()
    home.skill("gone", cli=("gone", "1.0.0"))
    assert "isn't on this machine" in row(check(home), "gone")["detail"]
