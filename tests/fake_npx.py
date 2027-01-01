#!/usr/bin/python3
"""Stands in for `npx skills` check, update and add, with Git repos on disk in place of GitHub.
`home.py` copies it into a throwaway home and fills in SETUP. `test_real.py` checks the real one."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SETUP: dict = {}
HOME = Path(os.environ["HOME"])
LOCK = HOME / ".agents/.skill-lock.json"
LEFT_OUT = {"metadata.json"}


def git(repo, *args):
    return subprocess.run(["/usr/bin/git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def install(source, name, link):
    repo = Path(SETUP["github"]) / source
    at = HOME / ".agents/skills" / name
    shutil.rmtree(at, ignore_errors=True)
    shutil.copytree(repo / "skills" / name, at, ignore=lambda _, names: LEFT_OUT & set(names))
    if name in SETUP["moved"] and str(HOME) == SETUP["home"]:
        (at / "SKILL.md").write_text("not what the preview showed\n")
    if link:
        (HOME / ".claude/skills").mkdir(parents=True, exist_ok=True)
        to = HOME / ".claude/skills" / name
        if not to.is_symlink():
            to.symlink_to(f"../../.agents/skills/{name}")
    return {
        "source": source, "sourceType": "github", "sourceUrl": f"file://{repo}", "skillPath": f"skills/{name}/SKILL.md",
        "skillFolderHash": git(repo, "rev-parse", f"HEAD:skills/{name}"),
        "installedAt": "2027-01-01T10:00:00.000Z", "updatedAt": "2027-01-01T10:00:00.000Z",
    }


def main():
    args = [a for a in sys.argv[1:] if a not in ("-y", "skills")]
    verb = args.pop(0)
    lock = json.loads(LOCK.read_text()) if LOCK.exists() else {"version": 3, "skills": {}, "dismissed": {}}
    forced = SETUP["status"]
    rows = []
    if verb == "check":
        rows = [{"name": n, "scope": "global", "status": s} for n, s in forced.items()]
    elif verb == "update":
        for n in [a for a in args if not a.startswith("-")]:
            had = lock["skills"][n]
            if forced.get(n) == "failed" or n in SETUP["fails_for_real"] and str(HOME) == SETUP["home"]:
                # The worst kind: it stops with the old folder gone.
                shutil.rmtree(HOME / ".agents/skills" / n)
                rows.append({"name": n, "status": "failed"})
                continue
            if had["skillFolderHash"] == git(Path(SETUP["github"]) / had["source"], "rev-parse", f"HEAD:skills/{n}"):
                rows.append({"name": n, "status": "up_to_date"})
                continue
            lock["skills"][n] = {**install(had["source"], n, False), "installedAt": had["installedAt"]}
            rows.append({"name": n, "status": "updated"})
    elif verb == "add":
        source = args.pop(0)
        names = [args[i + 1] for i, a in enumerate(args) if a == "-s"]
        if "-a" not in args:
            sys.exit("the real one would link this into some 75 agents' folders")
        if names == ["*"]:
            names = sorted(p.name for p in (Path(SETUP["github"]) / source / "skills").iterdir())
        for n in names:
            lock["skills"][n] = install(source, n, "claude-code" in args)
    if verb != "check":
        LOCK.write_text(json.dumps(lock, indent=2))
    for r in rows:
        if r["status"] == "failed":
            r["error"] = "GitHub didn't answer"
    print("Checking skills")
    if "--json" in args:
        print(json.dumps(rows, indent=2))
    sys.exit(1 if any(r["status"] in ("failed", "outdated") for r in rows) else 0)


if __name__ == "__main__":
    main()
