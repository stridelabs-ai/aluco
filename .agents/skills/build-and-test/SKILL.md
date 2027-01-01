---
name: build-and-test
description: Build Aluco, run its tests, and try it on a made-up machine without touching a real home folder. Use before and after changing anything in core, cli, window or tests.
metadata:
  internal: "true"
---

# Build and test Aluco

1. Once per checkout: `make setup`. It puts the pinned Blood compiler in `.tools/blood` and needs
   no password. Clang 19 or newer has to be there (`clang-19 lld-19` on Ubuntu, `clang lld` on
   Arch).
2. While working: `blood check` takes under a second. Then `make test` and `make functional`.
   One functional test: `make functional ARGS="-k manual"`.
3. To see it for yourself: `make try` builds a made-up machine in `build/try` and prints the
   command to use on it. Never run a debug build without `--root` on someone's real machine.

## Writing a functional test

Use the `home` fixture from `tests/conftest.py`. `home.agents()`, `home.skill(...)`, `home.cli(...)`,
`home.npx(...)` and `home.releases(...)` make a machine; `home.run(...)` runs the program on it. The
fixture fails the test if anything outside the throwaway home changed. Anything that starts a new
kind of process or write also belongs in `tests/test_sandbox.py`, which watches every file call.

When a test fails, read the whole assertion before changing the test: these have caught real bugs.
