"""A throwaway home folder with agents, skills and stand-in tools in it.

Nothing here uses your real home. Every `aluco` run gets `--root <this home>` and a second, bait
home as `HOME`; `conftest.py` fails the test if the bait changes by one byte.
"""

from __future__ import annotations

import hashlib
import json
import os
import shlex
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ALUCO = Path(os.environ.get("ALUCO_BIN", REPO / "build" / "aluco"))

FAKE_NPX = REPO / "tests/fake_npx.py"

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


def git(repo: Path, *args: str) -> str:
    who = ["-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]
    return subprocess.run(["git", *who, "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def git_hash(folder: Path) -> str:
    """The number Git gives a folder."""
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(folder, Path(tmp) / "x/skill")
        git(Path(tmp) / "x", "init", "-q")
        git(Path(tmp) / "x", "add", "-A", "-f")
        return git(Path(tmp) / "x", "rev-parse", f"{git(Path(tmp) / 'x', 'write-tree')}:skill")


@dataclass
class Home:
    path: Path
    bait: Path
    env: dict[str, str] = field(default_factory=dict)
    # What `umask` the program runs with. Some shells use 0o077, where new files are yours alone.
    umask: int = -1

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

    def publish(self, source: str, name: str, left_out: dict[str, str] | None = None) -> tuple[str, str]:
        """Puts a copy of a skill in a real Git repo that stands in for GitHub, with any files
        npx doesn't install. Returns its address and the number Git gives the folder."""
        repo = self.bait.parent / "github" / source
        if not repo.exists():
            repo.mkdir(parents=True)
            git(repo, "init", "-q")
            git(repo, "config", "uploadpack.allowAnySHA1InWant", "true")
            git(repo, "config", "uploadpack.allowFilter", "true")
        at = repo / "skills" / name
        shutil.rmtree(at, ignore_errors=True)
        shutil.copytree(self.path / ".agents/skills" / name, at)
        for path, text in (left_out or {}).items():
            (at / path).write_text(text)
        git(repo, "add", "-A", "-f")
        git(repo, "commit", "-q", "--allow-empty", "-m", "Publish")
        return f"file://{repo}", git(repo, "rev-parse", f"HEAD:skills/{name}")

    def npx_record(self, left_out: dict[str, str] | None = None, **sources: str) -> None:
        """Writes npx skills' record for skills that exist, as `name=source`. `left_out` are files
        the source has and npx didn't install."""
        skills = {}
        for name, source in sources.items():
            name = name.replace("_", "-")
            local = source.startswith("/")
            url, number = (source, "") if local else self.publish(source, name, left_out)
            skills[name] = {
                "source": source,
                "sourceType": "local" if local else "github",
                "sourceUrl": url,
                "skillPath": f"skills/{name}/SKILL.md",
                "skillFolderHash": number,
                "installedAt": "2026-12-06T10:00:00.000Z",
                "updatedAt": "2026-12-06T10:00:00.000Z",
            }
        self.file(".agents/.skill-lock.json", json.dumps({"version": 3, "skills": skills, "dismissed": {}}, indent=2))

    def cli(self, name: str, version: str, skills: dict[str, str] | None = None) -> None:
        """A CLI that follows the skill convention: `--version`, and `skill install`, which refuses a
        folder with files it didn't write unless it gets `--force`. It writes
        its skills into $HOME and links them for Claude."""
        lines = [f'if [ "$1" = --version ]; then echo "{name} version {version}"; exit 0; fi']
        lines.append('if [ "$1 $2" != "skill install" ]; then echo "unknown command" >&2; exit 2; fi')
        for skill, body in (skills or {name: f"Use {name} {version}.\n"}).items():
            text = f"---\nname: {skill}\ndescription: What {skill} does.\n---\n\n{body}"
            lines += [
                f'd="$HOME/.agents/skills/{skill}"',
                f'case " $* " in *" --force "*) ;; *) if [ -n "$(find "$d" -type f ! -name SKILL.md ! -name ".{name}-managed" 2>/dev/null)" ]; then echo "$d holds other files" >&2; exit 1; fi;; esac',
                'rm -rf "$d"; mkdir -p "$d" "$HOME/.claude/skills"',
                f'printf %s {shlex.quote(text)} > "$d/SKILL.md"',
                f'echo "managed by {name} skill install ({version})" > "$d/.{name}-managed"',
                f'case " $* " in *" --no-claude "*) ;; *) ln -sfn "../../.agents/skills/{skill}" "$HOME/.claude/skills/{skill}";; esac',
            ]
        lines.append(f'echo "installed {name}"')
        self.tool(name, "\n".join(lines))

    def releases(self, **newest: str) -> None:
        """Stands in for `git ls-remote --tags`, as `repo_name=version`."""
        cases = "\n".join(
            f'  *charliek/{repo}) printf "abc\\trefs/tags/v0.0.1\\nabc\\trefs/tags/v{v}\\n";;' for repo, v in newest.items()
        )
        self.tool("git", f'case " $* " in *" ls-remote "*) ;; *) exec /usr/bin/git "$@";; esac\nfor last; do :; done\ncase "$last" in\n{cases}\n  *) echo "fatal: repository not found" >&2; exit 128;;\nesac')

    def npx(self, moved: tuple[str, ...] = (), fails_for_real: tuple[str, ...] = (), **status: str) -> None:
        """Stands in for `npx skills`. `name=status` is what its check says. A skill in
        `fails_for_real` updates in a trial and then fails; one in `moved` comes out different."""
        setup = {
            "github": str(self.bait.parent / "github"), "home": str(self.path), "moved": moved, "fails_for_real": fails_for_real,
            "status": {n.replace("_", "-"): s for n, s in status.items()},
        }
        self.file(".local/bin/npx", FAKE_NPX.read_text().replace("SETUP: dict = {}", f"SETUP: dict = {setup!r}"), 0o755)

    def from_mise(self, name: str, shims: str = ".local/share/mise/shims", state: str = "installed", mise: str = ".local/bin/mise") -> None:
        """Has mise own a stand-in tool. As with the real one, the shim is a link to mise, which
        installs what's missing and sets what its settings say, so a trial must never run one. Each
        run leaves the home folder it had in `shim-ran`. `state` is `installed`, `missing` when it's
        in mise's settings only, `inactive` when only some project uses it, or `broken` when mise
        can't read its settings."""
        real = self.path / f"mise/installs/{name}/1/bin/{name}"
        real.parent.mkdir(parents=True, exist_ok=True)
        (self.path / ".local/bin" / name).rename(real)
        if state != "installed":
            real.unlink()
        self.file(mise, f"""#!/bin/sh
at="{self.path}/mise/installs"
case "${{0##*/}}" in mise*) ;; *) echo "$HOME" >> "{self.path}/shim-ran"; exec "$at/${{0##*/}}/1/bin/${{0##*/}}" "$@";; esac
if [ {state} = broken ] || [ "$HOME" != "{self.path}" ]; then printf 'mise ERROR Config files are not trusted.\\nmise ERROR Run with --verbose\\n' >&2; exit 1; fi
case "$1" in
  bin-paths) for d in "$at"/*/*/bin; do echo "$d"; done;;
  ls) [ {state} = missing ] && echo '{{"{"node" if name == "npx" else name}": [{{}}]}}' || echo '{{"ruby": [{{}}]}}';;
esac
""", 0o755)
        if not (self.path / shims / name).is_symlink():
            self.link(f"{shims}/{name}", str(self.path / mise))
        # Ahead of any real tool, as Omarchy and mise put it.
        self.env["PATH"] = f"{self.path / shims}:/usr/bin:/bin"

    def release(self, source: str, name: str, body: str, about: str = "") -> None:
        """A newer copy of a published skill."""
        repo = self.bait.parent / "github" / source
        f = repo / "skills" / name / "SKILL.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"---\nname: {name}\ndescription: {about or f'What {name} does.'}\n---\n\n{body}")
        git(repo, "add", "-A", "-f")
        git(repo, "commit", "-q", "-m", "Release")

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
            umask=self.umask,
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
