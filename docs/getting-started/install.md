# Install

| | Install script | Package | Your own build |
| --- | --- | --- | --- |
| **Needs a password** | No | Yes | Yes, for the system packages |
| **Goes in** | Your home folder | The system, for everyone | Your clone |
| **Updates** | `aluco self-update` | With the rest of your system | `git pull`, then build again |

Pick one. The script stops if a package is already there, so that you never have two.

## What it runs on

- Linux on x86-64 or arm64, as new as Ubuntu 24.04. Aluco is tested on Ubuntu 24.04 and Arch.
- The window also needs a desktop and a Vulkan driver. The command works without either.

Aluco uses a few tools when they're there: `npx` for skills from GitHub, `git` to look up newer
versions, and `ssh` for your other machines.

## Without a password

```sh
curl -fsSL https://stridelabs-ai.github.io/aluco/install.sh | sh
```

It downloads the newest release from GitHub, checks it, and puts it in `~/.local/share/aluco`, with a link
in `~/.local/bin` and an entry in your app menu. Where the window's libraries are missing, you get the
command alone, and it says what to install for the rest.

For the command alone anyway:

```sh
curl -fsSL https://stridelabs-ai.github.io/aluco/install.sh | sh -s -- --command-only
```

`aluco self-update` gets a newer release, `aluco self-update --back` returns to the one before, and
`aluco uninstall` removes it. Your skills and your agents' settings stay.

To read the script before it runs, [open it](https://stridelabs-ai.github.io/aluco/install.sh){ target=_blank }.

## Ubuntu and Pop!_OS

Add the StrideLabs repository once. If you have another StrideLabs tool from it, you can skip this:

```sh
sudo install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://apt.stridelabs.ai/pubkey.gpg | sudo tee /etc/apt/keyrings/apt-charliek.gpg > /dev/null
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/apt-charliek.gpg] https://apt.stridelabs.ai noble main" | sudo tee /etc/apt/sources.list.d/apt-charliek.list
```

Then:

```sh
sudo apt update
sudo apt install aluco
```

## Arch and Omarchy

Add the StrideLabs repository once, as
[its own page](https://github.com/charliek/apt-charliek#arch-linux--omarchy-pkgsstridelabsai) says. On
Omarchy, take its last step too, which keeps the repository when you change channels.

Then, on Omarchy:

```sh
omarchy update && omarchy pkg add aluco
```

On plain Arch:

```sh
sudo pacman -Syu aluco
```

## Try what's coming next

[A test build](../test-build.md) is made from each change. It starts out only reading, until you run
`aluco allow-changes`.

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
