"""What `aluco updates` finds, with stand-ins for git, npx and the CLIs."""

from __future__ import annotations

import json
import shutil
import subprocess

from home import folder_hash, row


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


def mark(home, name, cli, version):
    """Gives a skill the newer marker, worked out the way the `cli-skills` convention says to."""
    number = subprocess.run(
        f"find . -type f ! -path './.{cli}-managed' ! -name .DS_Store -printf '%P\\n' | LC_ALL=C sort | xargs -d '\\n' sha256sum -- | sha256sum",
        shell=True, cwd=home.path / ".agents/skills" / name, check=True, capture_output=True, text=True,
    ).stdout.split()[0]
    home.file(f".agents/skills/{name}/.{cli}-managed", f"managed by {cli} skill install ({version})\nfiles sha256 ({number})\n")


def test_a_marker_shows_edits_to_a_version_aluco_never_saw(home):
    home.cli("parcel", "0.3.0")
    home.releases(parcel="0.3.0")
    home.skill("parcel", cli=("parcel", "0.2.2"))
    home.file(".agents/skills/parcel/references/a b.md", "more\n")
    mark(home, "parcel", "parcel", "0.2.2")
    assert row(check(home), "parcel")["freshness"] == "behind_cli"
    home.file(".agents/skills/parcel/SKILL.md", "---\nname: parcel\n---\nmine now\n")
    assert row(home.run("--json", "status").json, "parcel")["freshness"] == "edited"


def test_a_new_cli_with_the_same_skill_leaves_nothing_to_update(home):
    home.cli("prox", "0.6.0", {"prox": "The same.\n"})
    home.releases(prox="0.6.0")
    home.skill("prox", body="The same.\n", cli=("prox", "0.5.1"))
    st = check(home)
    assert row(st, "prox")["freshness"] == "current"
    assert st["installers"]["clis"][0]["state"] == "current"


def test_a_build_from_source_that_keeps_its_version(home):
    home.cli("prox", "0.6.0", {"prox": "One.\n"})
    home.releases(prox="0.6.0")
    home.skill("prox", body="One.\n", cli=("prox", "0.6.0"))
    mark(home, "prox", "prox", "0.6.0")
    assert row(check(home), "prox")["freshness"] == "current"
    home.cli("prox", "0.6.0", {"prox": "Two, and longer.\n"})
    k = row(check(home), "prox")
    assert k["freshness"] == "behind_cli" and "under the same version" in k["detail"]


def test_an_update_leaves_out_a_link_you_removed(home):
    home.cli("prox", "0.6.0")
    home.skill("prox", cli=("prox", "0.5.1"), link_claude=False)
    pre = home.run("--json", "update", "prox").json
    assert pre["skills"][0]["runs"] == "prox skill install --no-claude"
    home.run("update", "prox", "--yes")
    assert "0.6.0" in home.read(".agents/skills/prox/SKILL.md")
    assert not (home.path / ".claude/skills/prox").is_symlink()


def test_an_update_replaces_a_copy_with_files_of_your_own_and_keeps_them(home):
    home.cli("prox", "0.6.0")
    home.skill("prox", cli=("prox", "0.5.1"))
    mark(home, "prox", "prox", "0.5.1")
    home.file(".agents/skills/prox/mine.md", "mine\n")
    pre = home.run("--json", "update", "prox").json["skills"][0]
    assert pre["runs"] == "prox skill install --force" and "saved first" in pre["warning"]
    home.run("update", "prox", "--yes")
    assert not (home.path / ".agents/skills/prox/mine.md").exists()
    home.run("undo", "--yes")
    assert home.read(".agents/skills/prox/mine.md") == "mine\n"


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


def test_a_file_npx_leaves_out_is_not_an_edit(home):
    """`npx skills` records the number of the folder on GitHub, `metadata.json` and all, but
    doesn't install that file."""
    home.skill("gauntlet")
    home.npx_record(left_out={"metadata.json": "{}"}, gauntlet="charliek/agent-skills")
    home.npx(gauntlet="up_to_date")
    assert row(home.status(), "gauntlet")["freshness"] == "unchecked"
    assert row(check(home), "gauntlet")["freshness"] == "current"
    (home.path / ".agents/skills/gauntlet/SKILL.md").write_text("mine now\n")
    assert row(home.status(), "gauntlet")["freshness"] == "edited"


def test_a_source_that_cant_be_asked_is_no_reason_to_say_edited(home):
    home.skill("gauntlet")
    home.npx_record(left_out={"metadata.json": "{}"}, gauntlet="charliek/agent-skills")
    shutil.rmtree(home.bait.parent / "github")
    home.npx(gauntlet="up_to_date")
    assert row(check(home), "gauntlet")["freshness"] == "current"


def test_npxs_own_number_still_counts(home):
    """Skills from a web address, and old records, have npx's own number."""
    home.skill("gauntlet")
    home.npx_record(gauntlet="charliek/agent-skills")
    lock = json.loads(home.read(".agents/.skill-lock.json"))
    lock["skills"]["gauntlet"]["skillFolderHash"] = folder_hash(home.path / ".agents/skills/gauntlet")
    home.file(".agents/.skill-lock.json", json.dumps(lock))
    assert row(home.status(), "gauntlet")["freshness"] == "unchecked"
    (home.path / ".agents/skills/gauntlet/SKILL.md").write_text("mine now\n")
    assert row(home.status(), "gauntlet")["freshness"] == "edited"
