# Skills that come with a CLI

Some command line tools bring a skill that teaches an agent to use them, and install it themselves:

```sh
prox skill install
```

The trouble comes later. You upgrade the CLI, and the skill still describes the old one. Aluco keeps
track of which version wrote each skill.

## What the two kinds of behind mean

| Aluco says | What happened | What to do |
| --- | --- | --- |
| behind its CLI | You upgraded the CLI, and its skill is from before | `aluco update prox` |
| its CLI is behind | A newer release of the CLI is out | Upgrade the CLI yourself, then update its skill |

A new CLI version with the same skill in it doesn't count as an update. The window's **Installers** page
has all of this side by side:

![The CLIs on one machine, and what npx skills installed](../pictures/installers.png)

## Add a CLI's skills

```sh
aluco add --cli parcel
```

```text
Add parcel

parcel: New (third-party, so read it first)
  Runs: parcel skill install
  SKILL.md: 6 added, 0 removed

Start new agent sessions to be sure they notice. Aluco saves everything first, so you can undo this for 30 days.

Go ahead? [y/N]
```

Aluco knows these CLIs: [codelens](https://github.com/charliek/codelens),
[craze](https://github.com/charliek/craze), [parcel](https://github.com/charliek/parcel),
[prox](https://github.com/charliek/prox), [roostctl](https://github.com/charliek/roost) and
[strix](https://github.com/charliek/strix).

For another one, say where it's released, at the end of `~/.config/aluco/config.toml`:

```toml
[cli.mytool]
repo = "your-name/mytool"
```

It's listed from then on, as soon as it's on your `PATH`. The same lines with a name from the list above
change where Aluco looks for that one.

A CLI's skills count as third-party until the owner of its repo is on your list, the same as for skills
from `npx skills`:

```sh
aluco mine add your-name
```

## Make your own CLI work with Aluco

Aluco needs three things from it:

1. **`mytool skill install`** writes its skills to `~/.agents/skills/NAME` and links each one from
   `~/.claude/skills`. With `--no-claude`, it leaves the links out. With `--force`, it replaces a
   folder that holds files it didn't write.
2. **A marker file** beside each `SKILL.md`, named `.mytool-managed`, that says which version wrote
   it:

    ```text
    managed by mytool skill install (1.4.0)
    ```

3. **Releases tagged `vX.Y.Z`** on GitHub. Aluco finds the newest one from the tags, so it needs no
   sign-in.

`mytool --version` helps too, so that Aluco can tell the version without installing anything.

A second line in the marker, `files sha256 (...)`, can hold a fingerprint of the files. Then Aluco
sees an edit even to a skill from a version it never saw. CLIs that leave it out still work.
