#!/usr/bin/env bash
# Runs the install commands from docs/test-build.md as they're written there, for the artifact NAME
# of this run, then looks around and removes Aluco. Only for a machine that's thrown away.
set -euo pipefail
: "${NAME:?}" "${GITHUB_RUN_ID:?This is for CI}"
cd "$(dirname "$0")/../.."
block=$(awk '/^```sh$/ { on = 1; next } /^```$/ { if (on) exit } on' docs/test-build.md)
grep -q 'gh run download' <<<"$block"
# The guide takes the newest build from main. Here it has to be this run's.
block=${block//gh run download/gh run download $GITHUB_RUN_ID}
block=${block//aluco-test-x86_64/$NAME}
echo "$block"
bash -euo pipefail -c "$block"
export PATH="$HOME/.local/bin:$PATH"
mkdir -p ~/.claude/skills/hello
printf -- '---\nname: hello\ndescription: Says hello.\n---\n' > ~/.claude/skills/hello/SKILL.md
aluco --version
aluco status | grep hello
# It fails, since nothing was changed, and says how to allow it.
{ aluco off hello --agent claude --yes 2>&1 && exit 1 || true; } | grep 'aluco allow-changes'
aluco uninstall --yes
[ ! -e ~/.local/bin/aluco ] && [ ! -e ~/.local/share/aluco ] && [ -f ~/.claude/skills/hello/SKILL.md ]
echo "The guide works."
