# Install

There's no release yet, so there's nothing to install from a package manager. Until there is, try a
test build or build Aluco yourself.

| | Test build | Your own build |
| --- | --- | --- |
| **Needs a password** | No | Yes, for the system packages |
| **Starts out** | Only reading, until you run `aluco allow-changes` | Asking before each change |
| **Updates** | Install a newer test build | `git pull`, then build again |

## What it runs on

- Linux on x86-64 or arm64, as new as Ubuntu 24.04. Aluco is tested on Ubuntu 24.04 and Arch.
- The window also needs a desktop and a Vulkan driver. The command works without either.

Aluco uses a few tools when they're there: `npx` for skills from GitHub, `git` to look up newer
versions, and `ssh` for your other machines.

## Try a test build

[Trying a test build](../test-build.md) has the steps. It takes one download with the GitHub command,
goes in your home folder, and removes itself again with `aluco uninstall`.

## Build it yourself

On Ubuntu 24.04, Pop!_OS 24.04 or Arch:

```sh
git clone https://github.com/stridelabs-ai/aluco
cd aluco
scripts/setup/linux-packages.sh window   # asks for your password. On Arch it updates the system too
scripts/setup/wgpu.sh                    # the graphics library, in /usr/local. Asks too
make setup                               # the Blood compiler, in this folder
make build build/aluco-window
build/aluco app
```

On Ubuntu and Pop!_OS, have `make`, `curl` and [uv](https://docs.astral.sh/uv/) first. The packages step
brings those on Arch only.

To type `aluco` from anywhere, link it into a folder your shell looks in:

```sh
mkdir -p ~/.local/bin
ln -s "$PWD/build/aluco" ~/.local/bin/aluco
```

**A build of your own can make changes from the start.** It shows each one and asks first. To have it
only read, as a test build does:

```sh
aluco allow-changes --stop
```

### Only the command

Without the window, there's less to install:

```sh
scripts/setup/linux-packages.sh command
make setup
make build
```

## Look around without your own setup

`--root` makes another folder the home folder for everything Aluco reads, runs and writes. In a clone,
this makes a pretend machine with five agents and 16 skills on it:

```sh
make try
```

It prints the commands to look at it with. The window opens on it too:

```sh
build/aluco --root "$PWD/build/try" app
```
