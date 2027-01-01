"""Takes a picture of every page on the made-up machine: `make pictures`. Also how to look at a
change yourself, or show it to someone."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from home import Home
from try_machine import build
from window import Window


def take(out: Path, width: int = 1180, height: int = 860) -> None:
    with tempfile.TemporaryDirectory(prefix="aluco-") as tmp:
        home = Home(path=Path(tmp) / "home", bait=Path(tmp) / "elsewhere")
        home.path.mkdir()
        home.bait.mkdir()
        build(home.path, home)
        home.run("updates")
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


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    take(folder)
    print("\n".join(str(p) for p in sorted(folder.glob("*.png"))))
