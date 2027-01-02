# Trying a test build

A test build has what's coming in the next release. This is how to try one, without a password, and how
to get rid of it again. For everyday use, [install a release](getting-started/install.md).

If Aluco came from `apt` or `pacman`, remove that first. The script stops when it finds one.

## Install

With the [GitHub command](https://cli.github.com), on the machine you want to try it on:

```sh
rm -rf ~/aluco-test
gh run download -R stridelabs-ai/aluco -n aluco-test-x86_64 -D ~/aluco-test
sh ~/aluco-test/install.sh
```

On an arm64 machine, use `aluco-test-aarch64`. Run the same three lines again for a newer build.

It goes in `~/.local/share/aluco`, with a link in `~/.local/bin`, in place of a release that the install
script put there. `aluco self-update` takes you back to the newest release. **It starts out only reading.** It
shows you every change it would make, and makes none until you run `aluco allow-changes`. A build you
made from a clone doesn't start that way: it asks before each change, and then makes it.

## What to try

1. **`aluco status`**, then **`aluco updates`**. Is anything wrong or missing for an agent you know
   well?
2. **`aluco app`**. Does the window open, and is the text sharp? Try it beside another window, at
   half the screen.
3. **`aluco problems`**. Is each one real, and would you fix it that way?
4. **Your own skills:** run `aluco mine add your-github-name`, and they stop counting as third-party.
5. **Your skills on a machine that lacks them:** `aluco add OWNER/REPO` takes every skill in a
   GitHub repo, and `aluco add --cli NAME` those that come with a CLI of yours. Both show what they'd
   write first, and make every agent here find them.
6. **A change:** `aluco allow-changes`, then turn one skill off in one agent and start that agent.
   Then `aluco undo`.
7. **Another machine:** `aluco machines add NAME`, with the name you give `ssh`, then
   `aluco machines setup NAME`.

## What to send back

- What looked wrong, and a screenshot if it's the window.
- `aluco --json status` holds your skills' names and folders, and your machine's name. Look through
  it before you share it.
- If the window didn't open: `~/.local/state/aluco/window.log`.

## Remove it

```sh
aluco uninstall
```

Your skills and your agents' settings stay. It tells you where its own notes and saved copies are,
in case you want those gone too.
