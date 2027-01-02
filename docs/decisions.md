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
| **No owner counts as yours until you say so**, so every skill from npx or a CLI starts as third-party | Guessing wrong would hide a warning | `aluco mine add your-name` |
| **A CLI is yours when the owner of its repo is**, with no setting of its own | One list says it for both. The CLIs that Aluco knows from the start are someone else's to most people | `Config.is_my_cli` in `core/config.blood` |
| **Tests find things in the window by its accessibility tree** and press with mouse events | They read like a person's steps and survive changes of color and place | Only `tests/window.py` knows how |
| **Another machine is reached by running `aluco` there over your own `ssh`** | Your SSH config, keys and Tailscale keep working, and nothing listens on the far side | `core/remote.blood` is the only file that starts `ssh` |
| **SSH never asks a question** (`BatchMode`) | A hidden password or sign-in prompt would look like a hang. A machine that wants one says so | Drop the option in `Place.ssh_args` |
| **Setting up a machine copies this same program there** | No password, no download, and both ends are the same version. It needs the same CPU type and Ubuntu 24.04 or newer | Point `Peer.set_up` at the install script |
| **Every change is a list of short steps** (`off:codex:deploy`), previewed, numbered, then made only if the number still fits | The terminal, the window and a far machine use one path, and what you read is what happens | `core/step.blood` and `core/plan.blood` |
| **An update runs in an empty home folder first**, and the real run has to write the same files | The preview shows the real text, which tells every agent what to do. If the source moved in between, the old copy comes back | Drop the comparison in `Change.act` |
| **Undo puts saved copies back**, and keeps any edit you made to a settings file since | It works the same for every installer. Copies stay 30 days in `~/.local/state/aluco/changes` | `KEEP_DAYS` in `core/history.blood` |
| **An edited skill is never updated unless you tick it** | Your edits would be replaced, though a copy is saved | `starts_ticked` in `window/updates.blood` |
| **A test build starts out only reading** | It's for trying on a real machine, where looking should be safe. `aluco allow-changes` lifts it | `Config.only_reads` |
| **A build from source asks before each change, but doesn't start out only reading** | Whoever builds it is past looking, and a build that suddenly stopped making changes would be a surprise. The README says so | Give source builds a version with `-test` in it |
| **In a narrow window, the page list moves to the top** and columns go before names do | A tiling desktop gives half a laptop screen, about 730 points. A list at the side took a quarter of that | `room` in `window/look.blood` has the widths |
| **The window packs its own typeface and graphics library**, and uses the system's for everything else | Those two differ most between systems. The others come with any desktop | `scripts/package/stage.sh` |
| **Every release file holds the same tree**, built on Ubuntu 24.04 for plain x86-64 | One thing to test, and it runs on older chips and on any system as new | `BLOOD_CPU` in `scripts/package/stage.sh` |
| **`install.sh` keeps each version in its own folder** and moves one link last | An update that breaks off changes nothing, and going back takes a second | `install.sh` |
| **A mistake in Aluco's own settings stops it, with the line to fix.** A name it doesn't know is let through | `read_only = "yes"`, or `read_only` under `[cli.prox]`, would otherwise be passed over in silence, and someone may be counting on it. A newer Aluco may have added names | `check_kinds` in `core/config.blood` |
| **At most 32 MB and 4,000 files of a skill are read.** Past that, nothing is said about edits | A skill can hold a model or a folder of packages, and reading one took 26 seconds | `TREE_BYTES` and `TREE_FILES` in `core/tree.blood` |
| **A tag that's a date isn't a release of a CLI with plain versions** | parcel tags its server by date in the same repo | `newest_tag` in `core/check.blood` |
| **The far side says when its answer starts** | A shell there can print a greeting first, and that isn't part of the answer | `ANSWER` in `core/remote.blood` |
| **A change that was stopped part way is undone by you, not by Aluco** | Half of it may be what you wanted. Its copies were saved before it began | `core/cutoff.blood` |
| **The window reads again after each change it makes**, and doesn't watch files yet | It's enough for what's done in the window. Everything that learns of a change sends `Changed`, which reads only what's on show and never twice at once | To watch files, send the same `Changed` from the main loop in `window/main.blood` |
