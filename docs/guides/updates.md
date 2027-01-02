# Updates and undo

Aluco doesn't update skills itself. It finds what's behind, shows you the new text, and then runs
whatever installed the skill.

## Check

```sh
aluco updates          # look now
aluco updates --last   # show the last answer again, without the network
```

Where a skill stands shows here and in `aluco status`:

| Word | What it means |
| --- | --- |
| up to date | It's what its source has now |
| update available | Its GitHub repo has a newer copy |
| behind its CLI | The CLI that wrote it is newer than the skill |
| its CLI is behind | A newer release of the CLI is out. Upgrade that first |
| edited here | You changed it since it was installed |
| local folder | It came from a folder on this machine, so there's nothing to compare |
| with its plugin | A Claude Code plugin keeps it up to date |
| kept by Omarchy | Omarchy keeps it up to date |
| can't tell | Nothing says where it came from |
| check failed | The check didn't finish. `aluco updates` says why |
| not checked | Run `aluco updates` |

## Read, then update

```sh
aluco update review    # one skill, or several names
aluco update --all     # everything the last check found behind
```

```text
Update 3 skills

prox: 0.5.0 to 0.5.1 (third-party, so read it first)
  Runs: prox skill install
  SKILL.md: 1 added, 1 removed

frontend-design: From anthropics/skills (third-party, so read it first)
  Runs: npx skills update -g frontend-design
  SKILL.md: 1 added, 0 removed

review: From your-name/skills
  Runs: npx skills update -g review
  SKILL.md: 1 added, 0 removed

Start new agent sessions to be sure they notice. Aluco saves everything first, so you can undo this for 30 days.

Go ahead? [y/N]
```

A skill is text that tells your agents what to do, so it's worth reading before you take it. The
command counts the changed lines. [The window](window.md) shows them, under **Read the changes**.

![The preview of an update, with the changed lines of one skill open](../pictures/review.png)

Aluco gets that preview by running the update in an empty home folder first. The real update has to
write the same files. If the source moved in between, the old copy comes back and Aluco says so.

**Skills you edited are left out of `--all`.** Name one to update it anyway. Your version is saved
first, and `aluco undo` brings it back.

## Undo

```sh
aluco undo             # the last change
aluco history          # all of them, with their numbers
aluco undo 4           # one of them
aluco undo 4 review    # one skill out of it
```

```text
NUMBER  WHEN      WHAT
4       just now  Update 3 skills
3       just now  Share 1 skill with every agent
2       just now  Undo: Turn off review
1       just now  Turn off review                 undone
```

Before any change, Aluco saves everything the change can touch. It keeps those copies for 30 days, in
`~/.local/state/aluco/changes`.

- Undo shows what it would do and asks, like any other change.
- If a settings file changed since, only Aluco's own lines go back.
- An undo is in the history too, so you can undo it by its number.

## In a script

`--yes` skips the question. To be sure that what you looked at is what happens, hand back the number
of the preview instead:

```sh
id=$(aluco --json off review --agent codex | jq -r .id)
aluco off review --agent codex --apply "$id"
```

If anything it rests on changed in between, nothing is written.
