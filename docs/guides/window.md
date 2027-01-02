# The window

```sh
aluco app
```

The window runs the same commands you'd type, so the two always agree. Nothing is written until you
press **Go ahead** on a page that shows all of it.

| Page | What's on it |
| --- | --- |
| **Skills** | Every skill in every agent. Press a cell to switch it, or a name for the details |
| **Updates** | What's behind, what would run, and what's left alone |
| **Problems** | What doesn't work, and a button where Aluco can fix it |
| **Installers** | The CLIs that bring skills and `npx skills`, and a place to add more skills |
| **Machines** | Your other machines, and what differs on them |
| **History** | The changes of the last 30 days, each with **Undo** |

## Switch skills

On **Skills**, press a cell to turn that skill on or off in that agent. You can press several. Then
press **Preview changes** to see what would be written, or **Discard**.

A skill's own page has the same switches, and says where each agent reads the skill from and where off
is saved:

![One skill, with a switch for each agent](../pictures/skill.png)

## Update

**Updates** starts with everything ticked except skills you edited. **Review** shows each skill's
changed files, and **Read the changes** opens the lines.

![The updates page](../pictures/updates.png)

## On another machine

**Open** on the Machines page shows all these pages for that machine. **Back to this machine** returns.

## Beside other windows

It fits half a laptop screen, or a third: the page list moves to the top, and some columns go.

![The window at half a screen](../pictures/narrow.png){ width="480" }

## If it doesn't open

`~/.local/state/aluco/window.log` says why. The usual reasons are that there's no Vulkan driver, or
no desktop, as over SSH. The `aluco` command works without either.
