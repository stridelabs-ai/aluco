# Settings and files

## Your settings

`~/.config/aluco/config.toml`. Aluco works without it. The commands below change single values in it
and leave the rest as you wrote it.

```toml
mine = ["your-name"]           # GitHub owners whose skills are yours
ignore = ["codex-manual"]      # problems you don't want to see
differs = ["build-box/prox"]   # differences that are there on purpose
read_only = false

[cli.mytool]
repo = "your-name/mytool"

[[machine]]
name = "build-box"
ssh = "build-box"
```

| Setting | What it does | Changed by |
| --- | --- | --- |
| `mine` | Skills from these GitHub owners, and from CLIs they release, don't count as third-party | `aluco mine` |
| `ignore` | Hides problems, by the ID that `aluco problems` prints | `aluco ignore` |
| `differs` | Differences between machines that don't count, as `MACHINE/SKILL` | `aluco compare --keep` |
| `read_only` | Aluco shows changes and makes none. Without it, a test build only reads and other builds don't | `aluco allow-changes` |
| `[cli.NAME]` `repo` | The GitHub repo a CLI is released from, for [one Aluco doesn't know](../guides/cli-skills.md#add-a-clis-skills) | You |
| `[[machine]]` `name`, `ssh` | Another machine, and what `ssh` calls it | `aluco machines` |

When you edit the file by hand, put `mine`, `ignore`, `differs` and `read_only` above the first line in
square brackets. TOML counts anything below one as part of it, and Aluco stops and says so. The
commands put each line in the right place.

## What Aluco writes

| Where | What's in it |
| --- | --- |
| `~/.config/aluco/config.toml` | Your settings |
| `~/.local/state/aluco/changes` | Copies for undo, kept for 30 days |
| `~/.local/state/aluco/checked.json` | The last check for updates |
| `~/.local/state/aluco/machines` | What each other machine had when it was last read |
| `~/.local/state/aluco/window.log` | What the window said when something went wrong |

Besides those, it changes only what a preview showed you: your agents' settings, and skills through
their installers.

`aluco uninstall` leaves these folders and tells you where they are.

## Folders that moved

Aluco follows the variables that your agents and tools use: `CLAUDE_CONFIG_DIR`, `CODEX_HOME`,
`GROK_HOME`, `CRAZE_HOME`, `XDG_CONFIG_HOME` and `XDG_STATE_HOME`.

With `--root DIR` or `ALUCO_ROOT`, it ignores all of them and uses only what's in that folder.
