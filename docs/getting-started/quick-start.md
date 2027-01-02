# Quick start

This takes you from seeing your skills to changing one and taking it back. The output is from a
made-up machine, so yours will look different.

## See what each agent loads

```sh
aluco status
```

```text
laptop  Ubuntu 24.04.5 LTS

SKILL            CLAUDE  CODEX  AGY     GROK    CRAZE   INSTALLED BY  VERSION
deploy           manual  auto!  manual  manual  manual  npx           not checked
frontend-design  auto    auto   auto    auto    auto    npx           not checked
old-notes        auto    none   none    auto    none    unknown       can't tell
prox             auto    auto   auto    auto    auto    prox          behind its CLI
review           auto    auto   auto    auto    auto    npx           not checked

5 skills, 1 behind, 2 problems. See: aluco problems
Nothing has been checked for updates yet. Run: aluco updates
```

| Word | What it means |
| --- | --- |
| `auto` | The agent may start the skill by itself |
| `manual` | It starts only when you type its name |
| `auto!` | The skill is marked manual, but this agent ignores that |
| `off` | Switched off in the agent's own settings |
| `none` | Not in any folder that the agent reads |
| `twice` | The agent loads it from two places |

`status` only reads this machine. It never uses the network.

## Check for updates

```sh
aluco updates
```

```text
Ready to update

frontend-design  anthropics/skills has a newer copy (third-party, so read it first)       npx skills update -g frontend-design
prox             Written by 0.5.0, and prox is now 0.5.1 (third-party, so read it first)  prox skill install
review           your-name/skills has a newer copy                                        npx skills update -g review

Left alone

old-notes  No marker and no npx record, so nothing says where it came from

1 skill up to date.
```

This looks things up and changes nothing. [Updates and undo](../guides/updates.md) has the rest.

Skills count as third-party until you say whose are yours, the ones a CLI brings too. Give your GitHub name, and any
organization you publish skills from:

```sh
aluco mine add your-name
```

## Find problems

```sh
aluco problems
```

```text
1. Codex can start 1 manual skill by itself
   It's marked manual in SKILL.md, which Codex doesn't read. It needs one small file, added where the skill comes from so that updates keep it.
   Add agents/openai.yaml:
      policy:
        allow_implicit_invocation: false
   To hide this: aluco ignore codex-manual

2. Codex, agy and craze can't find old-notes
   Moving it to ~/.agents/skills, with a link left for Claude, lets every agent see it.
   Preview the move: aluco share old-notes
   To hide this: aluco ignore missing-codex-agy-craze
```

Each one says what's wrong and, where Aluco can fix it, the command that does.

## Change something

Turn one skill off in one agent:

```sh
aluco off review --agent codex
```

```text
Turn off review

~/.codex/config.toml
   # My Codex settings
   model = "gpt-5"
  +
  +[[skills.config]]
  +name = "review"
  +enabled = false

Start new agent sessions to be sure they notice. Aluco saves everything first, so you can undo this for 30 days.

Go ahead? [y/N]
```

Every change works this way: you see all of it, then you're asked. Anything but `y` or `yes` leaves
things as they are.

!!! note

    A test build shows the change and stops there, until you run `aluco allow-changes`.

## Take it back

```sh
aluco undo
```

That undoes the last change. `aluco history` lists the others.

## Open the window

```sh
aluco app
```

[The window](../guides/window.md) does the same things with a mouse.
