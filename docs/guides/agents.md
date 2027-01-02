# Skills across agents

A skill is a folder with a `SKILL.md` in it. Agents look for those folders in different places, so a
skill that works in one can be missing in another. Aluco reads every place and shows the result in
one table.

## Where each agent looks

Aluco reads the folders for your personal skills, the ones you get in every project.

| Agent | Folders it reads | Where off is saved |
| --- | --- | --- |
| Claude Code | `~/.claude/skills` | `skillOverrides` in `~/.claude/settings.json` |
| Codex | `~/.codex/skills`, `~/.agents/skills` | `[[skills.config]]` in `~/.codex/config.toml` |
| agy | `~/.gemini/antigravity-cli/skills`, `~/.gemini/skills`, `~/.gemini/config/skills`, `~/.agents/skills` | `exclude` in `~/.gemini/config/skills.json` |
| Grok Build | `~/.grok/skills`, `~/.agents/skills`, `~/.claude/skills`, `~/.cursor/skills` | `disabled` in `~/.grok/config.toml` |
| craze, after 0.7.0 | `~/.craze/skills`, `~/.agents/skills` | `[skills.overrides]` in `~/.craze/config.toml` |
| craze, up to 0.7.0 | `~/.claude/skills`, `~/.agents/skills` | It has no switch for one skill |

- agy's own switch doesn't reach its first two folders, so Aluco can't turn a skill off there.
- Skills that a Claude Code plugin brings show up too. The plugin keeps those up to date.

So the one place that suits them all is **`~/.agents/skills`, with a link in `~/.claude/skills`**.
That's where Aluco puts what it adds.

## Turn a skill off in one agent

```sh
aluco off review --agent codex
aluco on review --agent codex
```

Leave out `--agent` for every agent at once. Name several skills, or repeat `--agent`, to do more in
one go:

```sh
aluco off review deploy --agent codex --agent grok
```

Off is one entry in the agent's own settings. The skill's files stay, and so do your comments and the
order of everything else in the file. Agents read their settings when they start, so start a new
session afterwards.

## Let every agent find a skill

When a skill sits in one agent's own folder, move it to the shared one:

```sh
aluco share old-notes
```

```text
Share 1 skill with every agent

Move ~/.claude/skills/old-notes to ~/.agents/skills/old-notes.
Link ~/.claude/skills/old-notes to ~/.agents/skills/old-notes.

Start new agent sessions to be sure they notice. Aluco saves everything first, so you can undo this for 30 days.

Go ahead? [y/N]
```

## Add skills

From a GitHub repo, through `npx skills`:

```sh
aluco add your-name/skills                 # every skill in it
aluco add your-name/skills release-notes   # only this one
```

```text
Add release-notes

release-notes: New
  Runs: npx skills add your-name/skills -s release-notes
  SKILL.md: 6 added, 0 removed

Start new agent sessions to be sure they notice. Aluco saves everything first, so you can undo this for 30 days.

Go ahead? [y/N]
```

Aluco tries the install in an empty folder first, so the preview shows the real files. Skills can
also [come with a CLI](cli-skills.md).

## Problems it looks for

`aluco problems` finds these:

| Problem | What you can do |
| --- | --- |
| Codex starts a skill that's marked manual | Add the small file it shows, where the skill comes from |
| An agent can't find a skill that others have | `aluco share SKILL` |
| A skill loads twice in one agent | `aluco unlink PATH`, when one of the two is a link |
| A link leads nowhere | `aluco unlink PATH` |
| Two different copies have the same name | Keep the one you want, and remove the other yourself |
| A skill is off in agy's settings, but in a folder its switch doesn't reach | Move the skill |
| A skill tells every agent to write in `~/.claude` | Change the skill where it comes from |
| A settings file can't be read | Fix the file. Aluco won't switch skills there until then |

Hide one you don't mind with the command it prints, such as:

```sh
aluco ignore codex-manual
aluco ignore codex-manual --undo   # show it again
```

### Manual skills in Codex

A skill is manual when its `SKILL.md` says `disable-model-invocation: true`. Codex doesn't read that.
It looks for `agents/openai.yaml` in the skill's folder instead:

```yaml
policy:
  allow_implicit_invocation: false
```

Add it in the repo the skill comes from. Added to the installed copy, the next update would take it
away again.
