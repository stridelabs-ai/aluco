"""Takes a picture of every page on the made-up machine: `make pictures`. Also how to look at a
change yourself, or show it to someone."""

from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

from home import Home
from server import Server
from try_machine import build
from window import Window


def machines(home: Home, folder: Path) -> Server:
    """Three more machines: one a little different, one without Aluco, and one that went away."""
    s = Server(folder, home)
    for name in ("build-box", "spare-box", "lab-box"):
        far = s.add(name, aluco=name != "lab-box")
        build(far.path, far)
        for gone in ("parcel", "shed"):
            shutil.rmtree(far.path / ".claude/skills" / gone, ignore_errors=True)
        home.run("machines", "add", name)
    far = s.folder / "build-box-home"
    (far / ".codex/config.toml").unlink(missing_ok=True)
    home.run("compare", "build-box", "--keep", "shed")
    home.run("machines")
    s.stop(1)
    return s


def take(out: Path, width: int = 1180, height: int = 860) -> None:
    with tempfile.TemporaryDirectory(prefix="aluco-") as tmp:
        home = Home(path=Path(tmp) / "home", bait=Path(tmp) / "elsewhere")
        home.path.mkdir()
        home.bait.mkdir()
        build(home.path, home)
        home.run("updates")
        others = machines(home, Path(tmp) / "ssh")
        try:
            with Window(home, width=width, height=height) as w:
                w.see("gauntlet")
                w.shot(out / "skills.png")
                for page in ["Updates 6", "Problems 4", "Installers"]:
                    w.click(page)
                    w.shot(out / f"{page.split()[0].lower()}.png")
                w.click("Skills 16")
                w.click("gauntlet")
                w.see("Back to all skills")
                w.shot(out / "skill.png")
                w.click("Machines 4")
                w.click("Compare", within="build-box")
                w.see("What differs on build-box")
                w.settle()
                w.click("Match frontend-design")
                w.shot(out / "machines.png")
                w.click("Updates 6")
                w.see("Include roost-tips")
                w.click(next(n.name for n in w.nodes() if n.name.startswith("Review ")))
                w.see("Nothing is written yet. This is everything that would change.")
                w.click("Read the changes")
                w.shot(out / "review.png")
                w.click("Go ahead")
                w.see("Undo all")
                w.shot(out / "result.png")
                w.click("Close")
                w.click("History")
                w.see("Undo")
                w.shot(out / "history.png")
        finally:
            others.close()


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    take(folder)
    print("\n".join(str(p) for p in sorted(folder.glob("*.png"))))
