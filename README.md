# Aluco

One place for the skills your coding agents use: what Claude Code, Codex, agy, Grok Build and
craze each find, what's out of date or broken, and a way to fix it that shows you the change
first.

Aluco is a desktop window and an `aluco` command for Linux. It's being built now, and there's no
release yet. [Trying a test build](docs/test-build.md) says how to look at it before then, without a
password.

![The grid of skills and agents](docs/pictures/skills.png)

- **See** how each skill starts in each agent: by itself, only when you ask, or not at all.
- **Switch** a skill off in one agent, through that agent's own settings.
- **Update** skills through whatever installed them: `npx skills`, or a CLI that brings its own. You
  read the changes first, because that text tells your agents what to do.
- **Do the same on your other machines** over SSH, and see what differs between them.
- **Undo** any of it for 30 days.

The command and the window do the same things. `aluco --help` lists them.

## License

MIT. See [LICENSE](LICENSE).
