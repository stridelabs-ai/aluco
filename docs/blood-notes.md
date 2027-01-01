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
- **The window asks the desktop for a title bar and GNOME on Wayland gives none.** See
  [step 2's notes](#the-window) once they're here.

## The window

To come with step 2.
