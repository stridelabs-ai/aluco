# Changelog

## [Unreleased]

- Installing the Arch package no longer prints "directory permissions differ" warnings.

## v0.0.1 — 2027-01-02

The first release. Aluco shows the skills that Claude Code, Codex, agy, Grok Build and craze load, and
changes them after showing you the change.

- **See what you have.** `aluco status`, `aluco problems` and `aluco updates` say what each agent loads,
  what's wrong and what's behind. Each takes `--json`.
- **Change it.** Turn a skill on or off in one agent, update it, add skills from GitHub or from a CLI that
  brings its own, share one with every agent, and remove a stray link. Each shows everything it would
  write first and asks. Comments and permissions in your settings files stay as they were.
- **Take it back.** `aluco undo` reverses any change for 30 days, also one that was cut off part way.
- **A window,** `aluco app`, that does the same things: the grid of skills and agents, one skill, updates,
  problems, installers and machines. It shows a change as soon as it's made, and works down to a narrow
  column.
- **Your other Linux machines,** over SSH. `aluco machines` lists them and sets Aluco up on one without a
  password, `-m NAME` runs a command there, and `aluco compare NAME` says what differs.
- **CLIs that bring skills:** craze, parcel, prox, strix, codelens and roostctl are known, and any other
  can be named in your settings. Aluco agrees with what each one's own `skill status` says.
- **Whose skills are yours.** Skills from anyone else are marked as third-party, so that you read them
  first. `aluco mine add OWNER` adds to the list.
- **Try it on a made-up home folder** with `--root DIR`, which nothing gets out of.
- **Install it** without a password from the docs site, or as a package for Ubuntu, Pop!_OS, Arch and
  Omarchy, on x86-64 and arm64.
