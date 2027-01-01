# Notes on Blood

What building Aluco showed about [Blood](https://github.com/anomalyco/blood), good and bad. Written
as it came up, on Blood 0.0.30.

## Good

- **Speed.** A type check of the whole project takes under half a second and a debug build about
  five. `aluco status` on a machine with eight skills takes 17 ms, and most of that is `craze
  --version`.
- **Capabilities are in the types.** A function that reads files says `needs { std.sys.Fs }`, so
  it was easy to keep every process start in one place and to see that nothing else starts one.
- **Errors have to be handled.** The compiler refuses a call whose failure nobody deals with. That
  caught a dozen missing cases on the first pass.
- **The standard library is wide.** Atomic writes, time limits on child processes, SHA-256, JSON
  from a `derive`, and a command line parser from a `derive` are all there.
- **The official TOML package edits in place** and keeps comments and order.
- **Error messages suggest the fix**, usually the right one.

## Bad, or surprising

- **No JSON editor that keeps comments and order**, so Aluco has its own (`core/jsonedit.blood`).
- **`std.sys.Fs.resolve` succeeds on a path that doesn't exist.** To know that a link leads
  somewhere, `stat` the result.
- **A child's program is looked up on the parent's `PATH`**, even when the child is given an
  environment of its own. Look the program up first and pass its full path.
- **The `diff` package needs `allow_ffi` and ten callback grants**, only because it also exports a
  C interface.
- **A catch-all arm can't read the error when a call can fail in more than one way.** Each type
  needs an arm of its own.
- **`catch { e: T => ... }` doesn't parse** for a single error type. Write `catch { e => ... }`.
- **A capturing closure can't be kept in a `let`**, and an array literal can't be passed where a
  `Vec` is wanted without `.to_vec()`.
- **The TOML editor can replace a list item but not add one.**
- **No type aliases**, so every drawing function spells out `mut v: ui.View<Msg>`.
- **`priv` means private to the namespace, not the file.** Two files can't both have a `SHARES`.

## The window

Good:

- **It draws off screen with the same code**, and the picture comes from the window itself. Tests
  need a Vulkan driver but no display, and a software driver is enough.
- **The accessibility tree is there to read** (`scene.a11y.pack_full`), with names, roles and
  places. Our tests find things by their words and press where they are. They never look at pixels.
- **Layout is easy to reason about**: rows, columns and grids with fixed, filling and hugging sizes.
- **A 3 MB program** opens in about a tenth of a second here.

Bad, or surprising:

- **It asks the desktop for a title bar, and GNOME on Wayland gives none.** `aluco app` starts the
  window through X11 there. Hyprland and COSMIC are fine.
- **A child process has no file descriptor to wait on**, so the window looks at running commands 25
  times a second while one runs, and not at all otherwise.
- **The closures passed to `Runner.next` can't share a value that one of them changes.** Work that
  touches processes happens in the loop's body, after each turn.
- **Linear values (files, children) spread**: every early return has to deal with them. It's right,
  and it takes a few tries.
- **No horizontal scrolling on Linux**, so each page has to fit a window 960 points wide. A test
  checks that.
- **Screen readers aren't connected on Linux yet**, although the tree for them is built.
- **The graphics driver writes a cache in the home folder.** With `--root`, that goes in the
  throwaway home too.
- `~/.local/blood/share/skill/std.sig` holds the exact std signatures of the installed release. The source checkout is newer than the release.
- **`View.vp()` doesn't make a page follow a resize; `View.width()` does.** With `vp()`, a window that
  a tiling desktop halves keeps its old layout until the next press. Seen in sway.
