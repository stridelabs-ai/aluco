# Other machines

Aluco can do everything it does here on your other Linux machines. It runs the same `aluco` command
there, over your own `ssh`. Nothing listens on the far side.

## Before you start

`ssh NAME` has to work without asking anything, so you need a key or Tailscale SSH. Aluco uses your
SSH settings as they are. It never answers a question for you: when a machine wants a password or a
sign-in, Aluco says so.

## Add one

Use the name you give `ssh`:

```sh
aluco machines add build-box
aluco machines add lab-box lab.example.net   # a name of your own, then what ssh calls it
```

Then see how they are:

```sh
aluco machines
```

```text
MACHINE    STATE        SKILLS  BEHIND  DIFFERS
this one   here         5       1
build-box  connected    5       1       1
lab-box    needs setup  ?       ?       ?

lab-box: SSH works, but aluco isn't there. Setting it up needs no password.
  Set it up with: aluco machines setup lab-box
```

## Set one up

```sh
aluco machines setup lab-box
```

This copies the `aluco` command you're running to `~/.local/bin` on that machine. It needs no password,
and nothing else there changes. The machine needs the same kind of processor as yours, and a system
as new as Ubuntu 24.04.

Run it again after you update Aluco here, so that both ends match.

## Run a command there

Put `-m NAME` on a command:

```sh
aluco -m build-box status
aluco -m build-box updates
aluco -m build-box off prox --agent grok
aluco -m build-box undo
```

You see the change and get asked here, and it happens there. Each machine keeps its own history.

When a machine can't be reached, `status` shows what it had the last time and says so.

## See what differs

```sh
aluco compare build-box
```

```text
SKILL  HERE         BUILD-BOX   TO MATCH
prox   Off in Grok  On in Grok  aluco -m build-box off prox --agent grok
```

Neither machine wins by itself. The last column is the command that makes the other machine match
this one. `--back` turns it round.

Some differences are meant to be there. Mark those, and they stop counting:

```sh
aluco compare build-box --keep prox
aluco compare build-box --unkeep prox
```

The window has a page for all of this:

![Three machines, and what differs on one of them](../pictures/machines.png)

## Take one off the list

```sh
aluco machines remove lab-box
```

Nothing on that machine changes. To remove `aluco` there, delete `~/.local/bin/aluco`.
