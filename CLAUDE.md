# Aluco

One place for the skills that Claude Code, Codex, agy, Grok Build and craze use: an `aluco`
command and a desktop window, for Linux, written in [Blood](https://github.com/anomalyco/blood).

## Layout

- `core/` (package `aluco`): everything Aluco knows and does. No printing and no window.
  - `agents.blood` is the **only** place that says which folders each agent reads and how its off
    switch is written. When an agent changes, change it there.
  - `place.blood`: every path, and the environment of every child process. `--root` lives here.
  - `scan.blood` reads, `check.blood` asks the network, `status.blood` and `problems.blood` work
    out what to say. `model.blood` is the JSON they say it in.
  - `jsonedit.blood` changes one value in a JSON file and leaves every other byte alone.
  - `plan.blood` and `install.blood` work out a change, `apply.blood` makes it, and `history.blood`
    keeps what's needed to undo it. `remote.blood` runs the same command on another machine.
- `cli/` (package `aluco_cli`): the command. `show.blood` turns a status into text.
- `window/` (package `aluco_window`): the window. `app.blood` is its state, and the rest draws.
- `tests/`: the built program, run from Python against throwaway homes.
- `install.sh`, `scripts/package/`: what people install, and how it's tried on clean systems. See
  [RELEASING.md](RELEASING.md).

## Rules

- **Never touch a real home folder while developing.** Run `aluco` with `--root DIR`, or use
  `make try`. Tests do this for you and fail if anything outside the root changes.
- Every path comes from `Place`, and every child process goes through `Place.run`. Nothing else
  reads `HOME`, and nothing else starts a process.
- Nothing is written without a preview that the person accepted. Aluco never edits skill files
  itself except to undo; installers do.
- A settings edit changes one entry. Comments, key order and everything else stay as they were.
- The window has no facts of its own. It runs `aluco ... --json`, for this machine and others.
- The JSON only gains fields. Raise `FORMAT` in `model.blood` if an older reader could be misled.
- Words on screen are short, plain and in sentence case.
- No private machine names, paths or addresses in code, tests, fixtures or screenshots. The repo
  is public.

## Commands

`make setup` once, then `make test` (seconds), `make functional` (seconds), `make all` (what CI
runs). `make try` opens a made-up machine to poke at.

Blood is young and changes fast, so the compiler is pinned in `scripts/setup/pins.env` and
`workspace.blood`. Use the `blood-upgrade` skill to move it. What we've learned about Blood is in
[docs/blood-notes.md](docs/blood-notes.md); add to it when something surprises you.

## Commits

`feat(core): ...`, `fix(window): ...`, `docs: ...`, `test: ...`, in the imperative. User-visible
changes get a line under `[Unreleased]` in `CHANGELOG.md`.
