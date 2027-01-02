# Build and test

Aluco is written in [Blood](https://github.com/anomalyco/blood). [Install](../getting-started/install.md#build-it-yourself)
has the steps to build it. The compiler's version is pinned, and `make setup` puts it in the clone's
own folder.

## Commands

| Command | What it does | Takes |
| --- | --- | --- |
| `make build` | Builds `build/aluco` | Seconds |
| `make test` | Checks types, lints and runs the unit tests | Seconds |
| `make functional` | Runs the built program against throwaway home folders | Seconds |
| `make window` | Drives the real window off screen | A minute or so |
| `make pictures` | Takes a picture of every page, in `build/pictures` | Seconds |
| `make all` | The three kinds of test | |
| `make try` | Makes a pretend machine to try things on | Seconds |

**Never try a change on your own home folder.** Use `make try`, or pass `--root DIR`. The tests do that
for you, and fail if anything outside the folder changes.

## How it's laid out

| Folder | What's in it |
| --- | --- |
| `core/` | Everything Aluco knows and does. No printing, and no window |
| `cli/` | The command |
| `window/` | The window. It has no facts of its own: it runs `aluco --json` |
| `tests/` | Python tests that run the built program |

`core/agents.blood` is the one place that says which folders each agent reads and how its off switch is
written. When an agent changes, that's the file to change.

[CLAUDE.md](https://github.com/stridelabs-ai/aluco/blob/main/CLAUDE.md) has the full layout and the
rules. [Decisions](../decisions.md) says why things are the way they are, and
[Notes on Blood](../blood-notes.md) what building with it has been like.

## These docs

The site is built with [Zensical](https://zensical.org). To see it while you write:

```sh
uv run --only-group docs zensical serve
```

It's at <http://localhost:7070/aluco/>, and follows your edits. Before you push:

```sh
uv run --only-group docs zensical build --strict
```

That fails on a broken link. A pull request runs it too, and a merge to `main` publishes the site.

The output and pictures in these pages come from made-up machines. `make pictures` takes the pictures.
