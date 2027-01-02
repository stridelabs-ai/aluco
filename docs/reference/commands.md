# Commands

`aluco --help` lists the commands, and `aluco COMMAND --help` explains one.

## For every command

| Option | What it does |
| --- | --- |
| `-m`, `--machine NAME` | Do it on [another machine](../guides/machines.md) |
| `--json` | Print JSON |
| `--root DIR` | Use `DIR` as the home folder for everything. `ALUCO_ROOT` does the same |
| `-h`, `--help` | Print help |
| `-V`, `--version` | Print the version |

`-m` works with every command that reads or changes skills, and with `history`, `undo`, `ignore`,
`mine`, `allow-changes` and `app`. The others are about this machine only.

## Look

| Command | What it does |
| --- | --- |
| `aluco status` | What each agent loads, and how each skill compares with where it came from |
| `aluco problems` | What behaves differently between agents, or can't work. `--all` includes the ones you ignored |
| `aluco updates` | Looks for newer copies and lists what's behind. `--last` shows the last answer |
| `aluco history` | The changes of the last 30 days |
| `aluco app` | Opens the window. With `-m`, on that machine. Without a desktop, as over SSH, it says so |

## Change

Each of these shows the whole change and asks. All of them take:

| Option | What it does |
| --- | --- |
| `-y`, `--yes` | Go ahead without asking |
| `--apply NUMBER` | Go ahead only if the preview would still have this number. It's `id` in the preview's JSON |

| Command | What it does |
| --- | --- |
| `aluco off SKILL...` | Turns skills off in an agent's own settings |
| `aluco on SKILL...` | Turns them back on |
| `aluco update SKILL...` | Updates skills through whatever installed them. `--all` for everything the last check found behind |
| `aluco add OWNER/REPO [SKILL...]` | Adds skills from a GitHub repo, all of them unless you name some |
| `aluco add --cli NAME` | Adds the skills that a CLI brings |
| `aluco share SKILL...` | Moves skills to the folder every agent reads, with a link for Claude |
| `aluco unlink PATH` | Removes a link to a skill. The skill stays |
| `aluco undo [NUMBER] [SKILL]` | Takes back the last change, or one by its number, or one skill in it |
| `aluco change STEP...` | Several changes at once |

`off` and `on` take `-a`, `--agent AGENT`, which is `claude`, `codex`, `agy`, `grok` or `craze`. Repeat
it for more than one. Without it, they mean every agent.

### Steps for `aluco change`

| Step | The same as |
| --- | --- |
| `off:AGENT:SKILL` | `aluco off SKILL --agent AGENT` |
| `on:AGENT:SKILL` | `aluco on SKILL --agent AGENT` |
| `update:SKILL` | `aluco update SKILL` |
| `add:SKILL:OWNER/REPO` | `aluco add OWNER/REPO SKILL` |
| `cli:NAME` | `aluco add --cli NAME` |
| `share:SKILL` | `aluco share SKILL` |
| `unlink:PATH` | `aluco unlink PATH` |

```sh
aluco change off:codex:prox off:grok:prox share:old-notes
```

## Other machines

| Command | What it does |
| --- | --- |
| `aluco machines` | Lists them and asks each how it is |
| `aluco machines add NAME [SSH]` | Adds one. `SSH` is what `ssh` calls it, when that isn't `NAME` |
| `aluco machines setup NAME` | Copies this `aluco` to it. `-y` skips the question |
| `aluco machines remove NAME` | Takes it off the list |
| `aluco compare NAME` | What differs there, and what would make it match this machine |

`compare` takes `--back` for the other way round, and `--keep SKILL` or `--unkeep SKILL` for a
difference that's there on purpose.

## Settings

| Command | What it does |
| --- | --- |
| `aluco ignore ID` | Stops showing one problem. `--undo` shows it again |
| `aluco mine` | Lists the GitHub owners whose skills are yours, so they don't count as third-party |
| `aluco mine add OWNER...` | Adds to that list |
| `aluco mine remove OWNER...` | Takes them off it |
| `aluco allow-changes` | Lets Aluco change things here. `--stop` makes it only read |

## Aluco itself

These work when [the install script](../getting-started/install.md#without-a-password) installed Aluco. A package
is updated and removed by your package manager.

| Command | What it does |
| --- | --- |
| `aluco self-update` | Gets the newest release. `--back` returns to the version before, and `--from FILE` installs an archive you have |
| `aluco uninstall` | Removes Aluco. Your skills and your agents' settings stay. `-y` skips the question |

## How it ends

| Code | Meaning |
| --- | --- |
| 0 | It worked, or there was nothing to do, or you said no |
| 1 | Something went wrong, or part of a change failed. What failed is back as it was |
| 2 | The command was typed wrong |

With `--json`, trouble comes as `{"error": "..."}`. Fields may be added to the JSON, but none are taken
away.
