"""Other machines for tests: a real SSH server on this one, where each name leads to a throwaway
home of its own."""

from __future__ import annotations

import getpass
import shutil
import socket
import subprocess
import time
from pathlib import Path

from home import ALUCO, Home

SSHD = shutil.which("sshd") or ("/usr/sbin/sshd" if Path("/usr/sbin/sshd").exists() else None)


class Server:
    """`add(name)` makes a machine. `home` gets an SSH config that reaches them and nothing else."""

    def __init__(self, folder: Path, home: Home):
        self.folder = folder
        self.home = home
        folder.mkdir(mode=0o700)
        for key in ("host", "user"):
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(folder / key)], check=True)
        self.running: list[subprocess.Popen] = []
        self.ports: dict[str, int] = {}
        home.file(".ssh/config", "", 0o600)

    def add(self, name: str, aluco: bool = True, agents: bool = True) -> Home:
        far = Home(path=self.folder / f"{name}-home", bait=self.home.bait)
        far.path.mkdir()
        if agents:
            far.agents()
        if aluco:
            (far.path / ".local/bin").mkdir(parents=True, exist_ok=True)
            shutil.copy(ALUCO, far.path / ".local/bin/aluco")
        # A login there: its own home folder, a short search path, and nothing from the tester's.
        enter = self.folder / f"{name}-enter"
        enter.write_text(f'#!/bin/sh\ncd {far.path}\nexec env -i HOME={far.path} ALUCO_ROOT={far.path} PATH=/usr/bin:/bin sh -c "$SSH_ORIGINAL_COMMAND"\n')
        enter.chmod(0o755)
        keys = self.folder / f"{name}-keys"
        keys.write_text(f'command="{enter}" {(self.folder / "user.pub").read_text()}')
        keys.chmod(0o600)
        with socket.create_server(("127.0.0.1", 0)) as s:
            port = s.getsockname()[1]
        conf = self.folder / f"{name}-sshd"
        conf.write_text(
            f"Port {port}\nListenAddress 127.0.0.1\nHostKey {self.folder / 'host'}\nAuthorizedKeysFile {keys}\n"
            f"PidFile {self.folder / name}.pid\nStrictModes no\nUsePAM no\nPasswordAuthentication no\nPermitRootLogin yes\n"
        )
        Path("/run/sshd").mkdir(exist_ok=True) if getpass.getuser() == "root" else None
        self.running.append(subprocess.Popen([SSHD, "-D", "-e", "-f", str(conf)], stderr=(self.folder / f"{name}.log").open("w")))
        self.ports[name] = port
        self.reach(name, port)
        end = time.monotonic() + 10
        while time.monotonic() < end:
            try:
                socket.create_connection(("127.0.0.1", port), 1).close()
                return far
            except OSError:
                time.sleep(0.02)
        raise AssertionError((self.folder / f"{name}.log").read_text())

    def reach(self, name: str, port: int) -> None:
        host = (self.folder / "host.pub").read_text().split()[:2]
        known = self.folder / "known_hosts"
        with known.open("a") as f:
            f.write(f"[127.0.0.1]:{port} {' '.join(host)}\n")
        with (self.home.path / ".ssh/config").open("a") as f:
            f.write(
                f"Host {name}\n  HostName 127.0.0.1\n  Port {port}\n  User {getpass.getuser()}\n  IdentityFile {self.folder / 'user'}\n"
                f"  IdentitiesOnly yes\n  UserKnownHostsFile {known}\n"
            )

    def stop(self, index: int = -1) -> None:
        self.running[index].terminate()
        self.running[index].wait(10)

    def close(self) -> None:
        for p in self.running:
            if p.poll() is None:
                p.terminate()
                p.wait(10)
