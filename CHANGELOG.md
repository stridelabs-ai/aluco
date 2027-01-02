# Changelog

## [Unreleased]

- `aluco status`, `aluco problems` and `aluco updates` read one machine: what each agent loads,
  what's wrong, and what's behind. Each takes `--json`, and `--root DIR` to work on a throwaway
  home folder.
- A window (`aluco app`) with five pages: the grid of skills and agents, one skill, updates,
  problems and installers.
- Documentation, at https://stridelabs-ai.github.io/aluco/.
- Other Linux machines over SSH: `aluco machines` lists them, sets Aluco up on one without a
  password, and shows what one had when it can't be reached. `-m NAME` runs a command there, and
  `aluco compare NAME` says what differs and what would match it. The window has a page for this.
- Skills installed from GitHub no longer read as edited when nothing changed. `npx skills` records
  Git's number for those, not its own.
- Changes: turn skills on or off in each agent, update them, add them from GitHub or from a CLI,
  share one with every agent, and remove a stray link. Each shows everything it would write first
  and asks, here or on another machine. `aluco undo` takes back any of them for 30 days.
- `install.sh` installs Aluco in your home folder without a password, updates it, goes back a version
  and removes it. Test builds come from CI and start out only reading, until `aluco allow-changes`.
- Packages for Ubuntu and Arch, installed on clean systems by CI.
- A release workflow: a version tag builds, tries and publishes Aluco, then tells the package repo.
- Reads the fingerprint that newer CLIs keep beside their skills, so an edit shows even when Aluco
  never saw the version that wrote it. A new CLI version with the same skill isn't an update.
- Turns one skill off in craze too, from the craze version that has a switch for it, and reads that
  version's own folder.
- Says the same as `skill status` in craze, parcel, prox, strix and roostctl. Updating a CLI's skill
  keeps a Claude link you removed removed, and replaces a copy with files of your own in it, which
  are saved first. A build from source that keeps its version number shows as an update.
- Works in a narrow window, down to about 420 points: the page list moves to the top, tables stack, and
  skills always keep their names.
- The setup script for the graphics library works in a shell that lets nobody else read new files.
- Says so when a line in Aluco's own settings is wrong, in place of passing over it. Stays fast with a
  skill that holds something huge. No longer takes parcel's server tags for releases of its command.
- Adding and updating skills works with an `npx` or a CLI that came from mise. Trying it first no
  longer downloads the tool again each time, and never installs anything.
- The install script works where nothing in `/tmp` may run, and recovers from a run that was cut off.
- Keeps every note in a settings file. Turning a skill back on, undo and removing a machine took out
  notes on the lines after Aluco's own, when nothing else followed.
- `aluco app` says so when there's no desktop to open on, and `aluco -m NAME app` opens on that machine.
  On a wide screen, a skill's switches stay near its name.
- Switching a skill and undoing a change keep every file's permissions as they were, in a shell with
  a strict umask too.
- A change that was stopped part way, by a power cut say, shows as not finished, and undo puts
  everything back. What it left half written is cleared up by the next change.
- Another machine whose login prints a greeting works. One whose SSH key changed is named as such.
- On a machine where Aluco only reads, `--yes` fails in place of leaving as if it had worked. Undoing
  an undo makes the first change undoable again.
- The window shows a change as soon as it's made. Leaving its page by the page list, without pressing
  Close, used to keep the old skills on show.
- `aluco mine add OWNER` says whose skills are yours, so they don't count as third-party. Until now that
  took an edit to the settings file.
- When a machine can't be read, the window says so on every page and offers to try again. It used to
  keep saying that it was reading.
- A skill that a CLI brings counts as third-party too, unless the owner of the CLI's repo is on your
  `aluco mine` list. For a CLI that Aluco doesn't know, it prints the lines to add to your settings.
- The install script runs straight from the docs site, with `curl ... | sh`. One that arrives cut short does
  nothing, and `--help` works there too.
