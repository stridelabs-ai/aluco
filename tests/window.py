"""Drives the real window through its control socket, the way a person would: find something by
the words on it, then press where it is."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from home import ALUCO, REPO, Home

WINDOW = Path(os.environ.get("ALUCO_WINDOW_BIN", REPO / "build" / "aluco-window"))


TEXT = "text"


@dataclass
class Node:
    role: str
    name: str
    value: str
    x: float
    y: float
    w: float
    h: float


class Window:
    def __init__(self, home: Home, width: int = 1180, height: int = 820, command: Path = ALUCO, headless: bool = True, machine: str = ""):
        # A Unix socket's path has to be short, so it can't sit deep in pytest's folders.
        self.socket = Path(f"/tmp/aluco-{os.getpid()}-{time.monotonic_ns() % 10**9}.sock")
        args = [str(WINDOW), "--root", str(home.path), "--command", str(command), "--control", str(self.socket)]
        args += ["--width", str(width), "--height", str(height), *(["--headless"] if headless else []), *(["--machine", machine] if machine else [])]
        keep = ("DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "XAUTHORITY", "VK_ICD_FILENAMES", "LD_LIBRARY_PATH")
        # The graphics driver keeps a cache in the home folder unless it is told not to.
        env = home.environment() | {"MESA_SHADER_CACHE_DISABLE": "true"} | {k: os.environ[k] for k in keep if k in os.environ}
        self.log = home.bait.parent / "window.log"
        self.process = subprocess.Popen(args, env=env, cwd=home.bait, stdout=self.log.open("w"), stderr=subprocess.STDOUT)
        self.wait_for(lambda: self.socket.exists(), "the control socket")

    def ask(self, **request):
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(15)
            s.connect(str(self.socket))
            s.sendall(json.dumps(request).encode() + b"\n")
            data = b""
            while not data.endswith(b"\n"):
                more = s.recv(65536)
                if not more:
                    break
                data += more
        reply = json.loads(data)
        assert reply["ok"], reply["error"]
        return reply

    def wait_for(self, test, what: str, seconds: float = 15):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if self.process.poll() is not None:
                raise AssertionError(f"the window closed with {self.process.returncode}: {self.log.read_text()}")
            if found := test():
                return found
            time.sleep(0.03)
        raise AssertionError(f"waited {seconds} seconds for {what}. It shows:\n{self.words() if self.socket.exists() else ''}")

    def nodes(self) -> list[Node]:
        return [Node(**n) for n in self.ask(do="tree")["nodes"]]

    def words(self) -> str:
        return "\n".join(n.name for n in self.nodes() if n.name)

    def find(self, name: str, within: str | None = None) -> Node | None:
        """The first node with exactly this name, or in the same line as `within`."""
        nodes = self.nodes()
        if within is None:
            return next((n for n in nodes if n.name == name), None)
        row = next((n for n in nodes if n.name == within), None)
        if row is None:
            return None
        middle = row.y + row.h / 2
        return next((n for n in nodes if n.name == name and n.y <= middle <= n.y + n.h), None)

    def same_line(self, n: Node, name: str) -> bool:
        row = self.find(name)
        return row is not None and n.y <= row.y + row.h / 2 <= n.y + n.h

    def line(self, name: str) -> list[str]:
        """The words in a table row, left to right, once each."""
        nodes = self.nodes()
        row = next(n for n in nodes if n.name == name and n.role == "button")
        middle = row.y + row.h / 2
        found = sorted((n.x, n.name) for n in nodes if n.name and n.role == TEXT and n.x >= row.x and n.y <= middle <= n.y + n.h)
        return [name, *[w for _, w in found if w != name]]

    def see(self, name: str, seconds: float = 15) -> Node:
        return self.wait_for(lambda: self.find(name), repr(name), seconds)

    def click(self, name: str, within: str | None = None) -> None:
        n = self.wait_for(lambda: self.find(name, within), repr(name))
        self.ask(do="click", x=n.x + n.w / 2, y=n.y + n.h / 2)

    def settle(self) -> None:
        self.wait_for(lambda: not self.ask(do="idle")["busy"], "the running commands to finish", 30)

    def shot(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        time.sleep(0.4)
        self.ask(do="shot", path=str(path))
        return path

    def close(self) -> None:
        self.process.terminate()
        self.process.wait(10)
        self.socket.unlink(missing_ok=True)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
