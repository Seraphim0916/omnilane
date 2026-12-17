#!/bin/bash
# Local setup only. Release archives must contain no tracked symbolic links.
set -eu
cd "$(dirname "$0")/.."
for dir in .claude .claude/skills; do
    if [ -L "$dir" ]; then
        echo "Refusing linked parent: $dir" >&2
        exit 1
    fi
    mkdir -p "$dir"
done
link=.claude/skills/verify
target=../../.agents/skills/verify
test -f .agents/skills/verify/SKILL.md
if [ ! -L "$link" ] && [ ! -e "$link" ]; then
    ln -s "$target" "$link"
fi
if [ ! -L "$link" ] || [ "$(readlink "$link")" != "$target" ] || [ ! "$link/SKILL.md" -ef .agents/skills/verify/SKILL.md ]; then
    echo "Conflicting verify entry. Left it unchanged." >&2
    exit 1
fi
echo "PASS local verify link"
