#!/bin/sh
# Složku odešle jako samostatnou větev s jediným commitem (data, mezivysledky, fotky): sh vetev.sh složka větev "zpráva"
set -e
R=$(cd "$(dirname "$0")/../.." && pwd); cd "$1"; rm -rf .git; git init -q -b "$2"
git config user.name "Kristína (Claude)"; git config user.email noreply@anthropic.com; git config http.postBuffer 524288000; git config core.compression 0
git add -A; git commit -qm "$3

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
git remote add origin "$(git -C "$R" remote get-url origin)"; git push -q -f origin "$2"; git ls-remote origin "$2"; rm -rf .git
