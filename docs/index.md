# Aluco

One place for the skills your coding agents use. Aluco shows what Claude Code, Codex, agy, Grok
Build and craze each load, what's out of date or broken, and a way to fix it that shows you the
change first.

It's a desktop window and an `aluco` command, for Linux.

```sh
curl -fsSL https://stridelabs-ai.github.io/aluco/install.sh | sh
```

That needs no password. There are [packages](getting-started/install.md) for Ubuntu, Pop!_OS, Arch and
Omarchy too.

![The grid of skills and agents](pictures/skills.png)

## What it does

- **Shows how each skill starts in each agent:** by itself, only when you ask, or not at all.
- **Switches a skill off in one agent,** through that agent's own settings.
- **Updates skills through whatever installed them:** `npx skills`, or a CLI that brings its own.
  You read the changes first, because that text tells your agents what to do.
- **Does the same on your other machines** over SSH, and shows what differs between them.
- **Undoes any of it** for 30 days.

## What it doesn't do

- **Nothing happens by itself.** Aluco checks for updates when you ask, and changes things when you
  say yes.
- **It isn't an installer.** `npx skills` and your CLIs still install and update their own skills.
  Aluco runs them for you.
- **It looks at your personal skills,** the ones every project gets. It doesn't read the skills
  inside a project's own folder.
- **It runs on Linux only** for now.

## Where to go next

- [Install](getting-started/install.md): the script, a package, or a build of your own.
- [Quick start](getting-started/quick-start.md): see your skills, fix one thing, take it back.
- [Skills across agents](guides/agents.md): which folders each agent reads, and how off works.
- [Commands](reference/commands.md): every command and option.
