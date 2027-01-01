# Releasing Aluco

The general way is `release-workflows:release`. This is what's particular to this repo.

    /release-workflows:release vX.Y.Z

The skill writes the `## vX.Y.Z` section of `CHANGELOG.md`, runs
`scripts/release/update-version.sh`, commits, tags and pushes. The tag starts
`.github/workflows/release.yml`, which:

1. checks that the tag matches `core/version.blood` and that `ci-success` passed on that commit;
2. builds on x86-64 and arm64, and installs the archive and both packages on clean Ubuntu and Arch
   systems;
3. makes a draft release, checks that every file is there, and publishes it. **That's the one step
   that can't be taken back**;
4. tells `charliek/apt-charliek` to publish the `.deb` and the Arch package. A prerelease
   (`vX.Y.Z-rc1`) skips this.

People with the install script get it from `aluco self-update`.

## Once, before the first release

- [ ] The release bot's GitHub App is installed on `stridelabs-ai/aluco`, or its two secrets are set
      here: `RELEASE_BOT_CLIENT_ID` and `RELEASE_BOT_APP_KEY`. Without them, the package repo picks a
      release up on its own next run.
- [ ] `charliek/apt-charliek` has an entry for `stridelabs-ai/aluco`, as it has for Cadence.
- [ ] A rule on `main` requires `ci-success`.
- [ ] A test build has been tried on real Omarchy and Pop!_OS machines (`docs/test-build.md`).

## When something fails

- **Before publishing:** nothing is public. Fix it and run the failed jobs again.
- **After publishing:** a public release is never rebuilt. Make a new version.
