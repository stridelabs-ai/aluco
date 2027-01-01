# Decisions

Choices made while building the first version, why, and how to go back on each.

| Choice | Why | To reverse it |
| --- | --- | --- |
| **The window only runs `aluco --json`.** It reads no files and uses no SSH itself | One set of facts for the terminal, the window and other machines, and trouble in the window can't stop the command | Move calls from `window/main.blood` into `core`. Nothing else depends on it |
| **`--root DIR` makes `DIR` the home folder for everything** | Trying and testing can't touch real settings, and it needs no container | It's one function, `Place.find` |
| **On GNOME, the window runs through X11** | Blood asks the desktop for a title bar, and GNOME on Wayland doesn't draw one | Remove the check in `cli/main.blood` once Blood draws its own |
| **`status` never uses the network.** `updates` asks, and its answer is kept | Status stays instant and works offline | Call `check` in the `Status` arm |
| **A CLI's newest version comes from its GitHub tags**, through `git` | No sign-in, no rate limit, and nothing to install | Change `newest_of` in `core/check.blood` |
| **Edits to a CLI's skill are found by a trial install** in an empty home | The marker has a version but no checksum | If the CLIs start writing a checksum, read that first |
| **No owner counts as yours until you say so**, so every npx skill starts as third-party | Guessing wrong would hide a warning | `mine = ["your-name"]` in the settings |
| **Tests find things in the window by its accessibility tree** and press with mouse events | They read like a person's steps and survive changes of color and place | Only `tests/window.py` knows how |
| **Another machine is reached by running `aluco` there over your own `ssh`** | Your SSH config, keys and Tailscale keep working, and nothing listens on the far side | `core/remote.blood` is the only file that starts `ssh` |
| **SSH never asks a question** (`BatchMode`) | A hidden password or sign-in prompt would look like a hang. A machine that wants one says so | Drop the option in `Place.ssh_args` |
| **Setting up a machine copies this same program there** | No password, no download, and both ends are the same version. It needs the same CPU type and Ubuntu 24.04 or newer | Point `Peer.set_up` at the install script |
