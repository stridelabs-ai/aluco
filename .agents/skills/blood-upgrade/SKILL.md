---
name: blood-upgrade
description: Try or adopt a newer release of the Blood compiler in Aluco, and report what broke. Use when asked to upgrade Blood, when the weekly Blood check fails, or when a Blood bug is said to be fixed.
metadata:
  internal: "true"
---

# Move Aluco to a newer Blood

Blood promises no backward compatibility yet, so treat each release as one that may break us.

1. Try it without changing the repo: `scripts/try-blood.sh 0.0.31` (or no number for the newest). It
   works in a copy, runs Blood's own migration, then every test, and prints what failed.
2. Read the release's `CHANGELOG.md` in the Blood repo for the parts we use: `std.sys`, `std.json`,
   `cli`, `toml`, `yaml`, `diff`, `ui`.
3. To adopt it: change `BLOOD_VERSION` and both checksums in `scripts/setup/pins.env` (they're in the
   release's `SHA256SUMS.txt`), and `toolchain` in `workspace.blood`. Check `WGPU_VERSION` against
   the version `pkg/ui/README.md` asks for.
4. `make setup`, then `blood rewrite --to VERSION` and read its diff, then `blood pkg lock`, then
   `make all`.
5. A test that fails only because words or colors moved can be updated. Any other failing test is a
   regression: fix our code or stay on the old version, and never skip the test.
6. Write what surprised you in `docs/blood-notes.md`, and remove notes that no longer hold.
