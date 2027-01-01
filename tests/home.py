"""A throwaway home folder with agents, skills and stand-in tools in it.

Nothing here uses your real home. Every `aluco` run gets `--root <this home>` and a second, bait
home as `HOME`; `conftest.py` fails the test if the bait changes by one byte.
"""

from __future__ import annotations

import hashlib
import json
import os
import shlex
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ALUCO = Path(os.environ.get("ALUCO_BIN", REPO / "build" / "aluco"))

AGENTS = ["claude", "codex", "agy", "grok", "craze"]


@dataclass
class Done:
    code: int
    out: str
    err: str

    @property
    def json(self):
        return json.loads(self.out)


def folder_hash(folder: Path) -> str:
    """The `skillFolderHash` npx skills 1.13 writes, worked out independently of Aluco."""
    h = hashlib.sha256()
    for path in sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()):
        body = (folder / path).read_bytes().replace(b"\r\n", b"\n")
        h.update(path.encode() + b"\0" + str(len(body)).encode() + b"\0" + body)
    return h.hexdigest()


@dataclass
class Home:
    path: Path
    bait: Path
    env: dict[str, str] = field(default_factory=dict)

    # -- the machine ---------------------------------------------------------------------------

    def file(self, name: str, text: str = "", mode: int = 0o644) -> Path:
        p = self.path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        p.chmod(mode)
        return p

    def read(self, name: str) -> str:
        return (self.path / name).read_text()

    def tool(self, name: str, script: str) -> Path:
        """A stand-in for a command line tool, found before any real one."""
        return self.file(f".local/bin/{name}", f"#!/bin/sh\n{script}\n", 0o755)

    def agents(self, *names: str) -> None:
        """Agents that look installed. craze answers its version, as Aluco asks it."""
        for n in names or AGENTS:
            self.tool(n, 'echo "craze 0.8.0"' if n == "craze" else f'echo "{n} 1.2.3"')

    def skill(
        self,
        name: str,
        root: str = ".agents/skills",
        body: str = "Do the thing.\n",
        manual: bool = False,
        cli: tuple[str, str] | None = None,
        link_claude: bool = True,
        description: str | None = None,
    ) -> Path:
        """A skill in `root`, linked from Claude's folder unless it's already there."""
        d = self.path / root / name
        mark = "disable-model-invocation: true\n" if manual else ""
        text = description or f"What {name} does."
        self.file(f"{root}/{name}/SKILL.md", f"---\nname: {name}\ndescription: {text}\n{mark}---\n\n{body}")
        if cli:
            self.file(f"{root}/{name}/.{cli[0]}-managed", f"managed by {cli[0]} skill install ({cli[1]})\n")
        if link_claude and not root.startswith(".claude"):
            self.link(f".claude/skills/{name}", f"../../{root}/{name}")
        return d

    def link(self, at: str, to: str) -> None:
        p = self.path / at
        p.parent.mkdir(parents=True, exist_ok=True)
        p.symlink_to(to)

    def npx_record(self, **sources: str) -> None:
        """Writes npx skills' record for skills that exist, as `name=source`."""
        skills = {}
        for name, source in sources.items():
            name = name.replace("_", "-")
            local = source.startswith("/")
            skills[name] = {
                "source": source,
                "sourceType": "local" if local else "github",
                "sourceUrl": source if local else f"https://github.com/{source}.git",
                "skillPath": f"skills/{name}/SKILL.md",
                "skillFolderHash": "" if local else folder_hash(self.path / ".agents/skills" / name),
                "installedAt": "2026-12-06T10:00:00.000Z",
                "updatedAt": "2026-12-06T10:00:00.000Z",
            }
        self.file(".agents/.skill-lock.json", json.dumps({"version": 3, "skills": skills, "dismissed": {}}, indent=2))

    def cli(self, name: str, version: str, skills: dict[str, str] | None = None) -> None:
        """A CLI that follows the skill convention: `--version`, and `skill install`, which writes
        its skills into $HOME and links them for Claude."""
        lines = [f'if [ "$1" = --version ]; then echo "{name} version {version}"; exit 0; fi']
        lines.append('if [ "$1 $2" != "skill install" ]; then echo "unknown command" >&2; exit 2; fi')
        for skill, body in (skills or {name: f"Use {name} {version}.\n"}).items():
            text = f"---\nname: {skill}\ndescription: What {skill} does.\n---\n\n{body}"
            lines += [
                f'd="$HOME/.agents/skills/{skill}"',
                'rm -rf "$d"; mkdir -p "$d" "$HOME/.claude/skills"',
                f'printf %s {shlex.quote(text)} > "$d/SKILL.md"',
                f'echo "managed by {name} skill install ({version})" > "$d/.{name}-managed"',
                f'ln -sfn "../../.agents/skills/{skill}" "$HOME/.claude/skills/{skill}"',
            ]
        lines.append(f'echo "installed {name}"')
        self.tool(name, "\n".join(lines))

    def releases(self, **newest: str) -> None:
        """Stands in for `git ls-remote --tags`, as `repo_name=version`."""
        cases = "\n".join(
            f'  *charliek/{repo}) printf "abc\\trefs/tags/v0.0.1\\nabc\\trefs/tags/v{v}\\n";;' for repo, v in newest.items()
        )
        self.tool("git", f'for last; do :; done\ncase "$last" in\n{cases}\n  *) echo "fatal: repository not found" >&2; exit 128;;\nesac')

    def npx(self, **status: str) -> None:
        """Stands in for `npx skills check`, as `name=status`."""
        rows = [
            {"name": n.replace("_", "-"), "scope": "global", "status": s, **({"error": "GitHub didn't answer"} if s == "failed" else {})}
            for n, s in status.items()
        ]
        code = 1 if "outdated" in status.values() else 0
        self.tool("npx", f"echo 'Checking skills'\ncat <<'JSON'\n{json.dumps(rows, indent=2)}\nJSON\nexit {code}")

    # -- running aluco -------------------------------------------------------------------------

    def environment(self) -> dict[str, str]:
        return {"HOME": str(self.bait), "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", **self.env}

    def command(self, *args: str) -> list[str]:
        return [str(ALUCO), "--root", str(self.path), *args]

    def run(self, *args: str, code: int = 0, stdin: str | None = None, wrap: tuple[str, ...] = ()) -> Done:
        r = subprocess.run(
            [*wrap, *self.command(*args)],
            env=self.environment(),
            cwd=self.bait,
            input=stdin if stdin is not None else "",
            capture_output=True,
            text=True,
            timeout=50,
        )
        assert r.returncode == code, f"aluco {' '.join(args)} left with {r.returncode}\n{r.stdout}\n{r.stderr}"
        return Done(r.returncode, r.stdout, r.stderr)

    def status(self):
        return self.run("--json", "status").json

    def start(self, skill: str, agent: str) -> str:
        """How one skill starts in one agent, as `aluco status` has it."""
        return cell(self.status(), skill, agent)["start"]


def row(status, skill: str):
    return next(k for k in status["skills"] if k["name"] == skill)


def cell(status, skill: str, agent: str):
    return next(c for c in row(status, skill)["cells"] if c["agent"] == agent)


def problem(status, start: str):
    found = [p for p in status["problems"] if p["id"].startswith(start)]
    return found[0] if found else None


def snapshot(folder: Path) -> dict[str, tuple]:
    """Everything about a folder that a write would change."""
    out = {}
    for p in sorted([folder, *folder.rglob("*")]):
        st = p.lstat()
        if p.is_symlink():
            what = ("link", os.readlink(p))
        elif p.is_dir():
            what = ("dir", st.st_mtime_ns)
        else:
            what = ("file", st.st_mode, st.st_mtime_ns, p.read_bytes())
        out[str(p.relative_to(folder))] = what
    return out
