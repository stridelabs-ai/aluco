"""Builds the made-up machine that `make try`, the window tests and the screenshots use."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from home import Home


def build(path: Path, home: Home | None = None) -> Home:
    """A busy machine: every state the grid, Updates, Problems and Installers can show."""
    home = home or Home(path=path, bait=path / "elsewhere/home")
    home.agents()
    mine = ["gauntlet", "watch-pr", "release", "merge-pr", "deploy-build", "discovery"]
    for name in mine:
        body = "Read the brief first.\n" + ("Save the plan in ~/.claude/plans/.\n" if name == "gauntlet" else "")
        home.skill(name, body=body, manual=name in {"gauntlet", "release", "merge-pr", "deploy-build"}, description=ABOUT[name])
    for name in ["shed", "frontend-design", "web-design-guidelines", "find-skills", "pr-notes", "roost-tips"]:
        home.skill(name, description=ABOUT[name])
    home.npx_record(
        **{n.replace("-", "_"): "charliek/agent-skills" for n in mine},
        shed="charliek/shed",
        frontend_design="anthropics/skills",
        web_design_guidelines="vercel-labs/agent-skills",
        find_skills="vercel-labs/skills",
        pr_notes="/work/pr-notes",
        roost_tips="charliek/agent-skills",
    )
    with (path / ".agents/skills/roost-tips/SKILL.md").open("a") as f:
        f.write("My own extra step.\n")
    home.npx(
        **{n.replace("-", "_"): "up_to_date" for n in mine} | {"gauntlet": "outdated", "watch_pr": "outdated"},
        shed="outdated", frontend_design="outdated", web_design_guidelines="up_to_date", find_skills="failed", roost_tips="up_to_date",
    )
    for name, source, more in [
        ("gauntlet", "charliek/agent-skills", "Ask for a second review when the first one finds something serious.\nStop when two reviews in a row find nothing.\n"),
        ("watch-pr", "charliek/agent-skills", "Answer a review comment on its own thread.\n"),
        ("shed", "charliek/shed", "Name the machine after the branch.\n"),
        ("frontend-design", "anthropics/skills", "Pick one typeface and stay with it.\n"),
    ]:
        home.release(source, name, f"{'Read the brief first.' if name in mine else 'Do the thing.'}\n{more}", ABOUT[name])
    home.cli("craze", "0.8.0")
    home.cli("parcel", "0.3.0")
    home.cli("prox", "0.5.0")
    home.skill("craze", body="Use craze 0.8.0.\n", cli=("craze", "0.8.0"), description="What craze does.")
    home.skill("parcel", cli=("parcel", "0.2.2"), description=ABOUT["parcel"])
    home.skill("prox", body="Use prox 0.5.0.\n", cli=("prox", "0.5.0"), description="What prox does.")
    home.releases(craze="0.8.0", parcel="0.3.0", prox="0.5.1")
    home.skill("old-helper", root=".claude/skills", description=ABOUT["old-helper"])
    home.file("plugin/skills/craze/SKILL.md", "---\nname: craze\ndescription: Comes with the plugin.\n---\n")
    home.file(".claude/settings.json", json.dumps({"model": "opus", "enabledPlugins": {"craze@craze": True}, "skillOverrides": {"deploy-build": "off"}}, indent=2) + "\n")
    installed = {"craze@craze": [{"scope": "user", "installPath": str(path / "plugin"), "version": "0.8.0"}]}
    home.file(".claude/plugins/installed_plugins.json", json.dumps({"version": 2, "plugins": installed}))
    home.file(".codex/config.toml", '# My Codex settings\nmodel = "gpt-5"\n\n[[skills.config]]\nname = "frontend-design"\nenabled = false\n')
    home.file(".gemini/config/skills.json", '{\n  "exclude": [\n    "deploy-build"\n  ]\n}\n')
    home.file(".grok/config.toml", '[skills]\ndisabled = ["deploy-build"]  # too eager\n')
    home.file(".config/aluco/config.toml", 'mine = ["charliek"]\n')
    return home


ABOUT = {
    "gauntlet": "Takes a scope brief through a reviewed plan, gated commits and a watched pull request.",
    "watch-pr": "Watches a pull request until its checks pass and its reviews are answered.",
    "release": "Cuts a release: changelog, tag, and the package repos.",
    "merge-pr": "Merges a pull request once everything on it is green.",
    "deploy-build": "Deploys a finished build and checks that it came up.",
    "discovery": "Looks into an idea before any code is written.",
    "shed": "Runs an agent in a small machine of its own.",
    "frontend-design": "Designs and builds web pages that don't look generated.",
    "web-design-guidelines": "Checks a page against common web design guidelines.",
    "find-skills": "Finds skills to install for what you're doing.",
    "pr-notes": "Writes up a pull request in your own format.",
    "roost-tips": "Tips for working in Roost.",
    "parcel": "Publishes a page to a private link.",
    "old-helper": "An older helper that only Claude can find.",
}


if __name__ == "__main__":
    where = Path(sys.argv[1]).resolve()
    if where.exists():
        if not (where / ".aluco-made-up-machine").exists():
            sys.exit(f"{where} exists and isn't a made-up machine, so it was left alone")
        shutil.rmtree(where)
    where.mkdir(parents=True)
    (where / ".aluco-made-up-machine").touch()
    build(where)
    print(f"Made {where}. Look at it with:\n\n  build/aluco --root {where} updates\n  build/aluco --root {where} status\n")
