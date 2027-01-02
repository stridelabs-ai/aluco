# Releasing Aluco

    /release vX.Y.Z

The `release` skill does the same here as in our other repos. This is what's particular to this one.

## What happens

1. **The skill, on your machine,** from a clean `main` whose `ci-success` is green:
   - turns the notes under `## [Unreleased]` in `CHANGELOG.md` into `## vX.Y.Z — YYYY-MM-DD`, leaves an
     empty `## [Unreleased]` above it, and commits that as `docs(changelog): vX.Y.Z entry`. The notes
     are written as changes go in, so look for what's missing and don't start over from the commits;
   - runs `scripts/release/update-version.sh X.Y.Z`, and commits it as `chore(version): bump to X.Y.Z`.
     When the code already has that version there's nothing to commit;
   - tags, and pushes both together.
2. **`.github/workflows/release.yml`, on the tag:**
   - checks that the tag matches `core/version.blood`, and waits for `ci-success` on that commit;
   - builds on x86-64 and arm64, and installs the archive and both packages on clean Ubuntu and Arch
     systems;
   - makes a draft release with that section of the changelog, checks that every file is there, and
     publishes it. **That's the one step that can't be taken back**;
   - tells `charliek/apt-charliek` to publish the `.deb` and the Arch package. A prerelease
     (`vX.Y.Z-rc1`) skips this.

## Where people get it

| | From | Newer versions |
| --- | --- | --- |
| Ubuntu, Pop!_OS | `apt.stridelabs.ai` | `apt` |
| Arch, Omarchy | `pkgs.stridelabs.ai` | `pacman`, `omarchy update` |
| Without a password | `https://stridelabs-ai.github.io/aluco/install.sh`, which downloads the GitHub release | `aluco self-update` |

The docs site serves `install.sh` from `main`, so it has to keep working with the newest release, not only
with the next one.

## Version files

`scripts/release/update-version.sh` sets `core/version.blood` and the `package.blood` of `core`, `cli` and
`window`. A test fails when they differ. The versions in `package.lock` are those of Blood's own packages.

## Set up once

- [x] The secrets `RELEASE_BOT_CLIENT_ID` and `RELEASE_BOT_APP_KEY`, which let the last step reach the
      package repo. The bot's app has to be installed on `charliek/apt-charliek`, not here. Without
      them, the package repo picks a release up the next time anything is published.
- [ ] An entry for Aluco in `charliek/apt-charliek`, in place before the first release. It's passed over
      until there is one.
- [ ] A test build tried on real Omarchy and Pop!_OS machines (`docs/test-build.md`).

A rule on `main` that requires `ci-success` is worth having, and has to let an admin past: the skill pushes
commits that CI hasn't seen yet. `release.yml` refuses a commit that fails CI either way.

## When something fails

- **Before publishing:** nothing is public. Fix it and run the failed jobs again.
- **After publishing:** a public release is never rebuilt. Make a new version.
- **The packages didn't show up:** run `publish.yml` in `charliek/apt-charliek` by hand. It looks at every
  package each time.
