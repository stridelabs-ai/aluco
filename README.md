# Aluco

One place for the skills your coding agents use: what Claude Code, Codex, agy, Grok Build and
craze each find, what's out of date or broken, and a way to fix it that shows you the change
first.

Aluco is a desktop window and an `aluco` command for Linux. The
[documentation](https://stridelabs-ai.github.io/aluco/) says how to use it.

![The grid of skills and agents](docs/pictures/skills.png)

- **See** how each skill starts in each agent: by itself, only when you ask, or not at all.
- **Switch** a skill off in one agent, through that agent's own settings.
- **Update** skills through whatever installed them: `npx skills`, or a CLI that brings its own. You
  read the changes first, because that text tells your agents what to do.
- **Do the same on your other machines** over SSH, and see what differs between them.
- **Undo** any of it for 30 days.

The command and the window do the same things. `aluco --help` lists them.

## Install

Without a password, in your home folder:

```sh
curl -fsSL https://stridelabs-ai.github.io/aluco/install.sh | sh
```

There are packages for [Ubuntu and Pop!_OS](https://stridelabs-ai.github.io/aluco/getting-started/install/#ubuntu-and-pop_os)
and for [Arch and Omarchy](https://stridelabs-ai.github.io/aluco/getting-started/install/#arch-and-omarchy) too.
It needs a system as new as Ubuntu 24.04, on x86-64 or arm64.

## Build it yourself

On Ubuntu 24.04, Pop!_OS 24.04 or Arch:

```sh
scripts/setup/linux-packages.sh window   # asks for your password. On Arch it updates the system too
scripts/setup/wgpu.sh                    # the graphics library, in /usr/local. Asks too
make setup                               # the Blood compiler, in this folder
make build build/aluco-window
build/aluco app
```

**A build of your own can make changes from the start.** It shows each one and asks first, as a
release does. Only a [test build](docs/test-build.md) starts out just reading. For the same from
yours, run `build/aluco allow-changes --stop`.

## License

MIT. See [LICENSE](LICENSE).
