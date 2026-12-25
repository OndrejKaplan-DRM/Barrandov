#!/bin/sh
# Běhová data do osiřelé větve „data“ (jediný commit, přepisuje se)
set -e
Z=/home/claude/data_zdroj; python3 "$(dirname "$0")/sestav.py" --nebalit --cil $Z
D=/home/claude/data_vetev; rm -rf $D; mkdir -p $D/data; cp $Z/data/* $D/data/
cat > $D/README.md <<'T'
# Běhová data aplikace Barrandov
Vyrobená skripty z větve `main` (`tools/`). Větev má vždy jediný commit a přepisuje se. Licence dat: `CREDITS.md` ve větvi `main`.
T
cd $D; git init -q -b data; git config user.name "Kristína (Claude)"; git config user.email noreply@anthropic.com; git config http.postBuffer 524288000
git add -A; git commit -qm "Běhová data $(date +%F' '%H:%M)

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"; git remote add origin "$(git -C /home/claude/repo/Barrandov remote get-url origin)"; git push -q -f origin data; git ls-remote origin data; du -sh .git | cut -f1
