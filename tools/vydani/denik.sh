#!/bin/sh
# Deník projektu do STANDARDS: spojí řádky (nepřepisuje), obnoví globální výtah, odešle. STANDARDS=složka klonu, výchozí /home/claude/standards
R=$(cd "$(dirname "$0")/../.." && pwd); cd "${STANDARDS:-/home/claude/standards}" && git pull -q --rebase --autostash 2>&1 | tail -1; D=denik/journal/barrandov.jsonl; T=$(mktemp)
awk '!s[$0]++' $D "$R/.std/journal.jsonl" > "$T" && cat "$T" > $D; rm -f "$T"; python3 scripts/std.py digest --global denik/journal --out denik/global.md > /dev/null
git add -A denik; git -c user.name="Kristína (Claude)" -c user.email=noreply@anthropic.com commit -q --author="Kristína (Claude) <noreply@anthropic.com>" -m "Deník Barrandov

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"; git push -q origin HEAD:main 2>&1 | grep -v "moved\|Please\|https"; git status -sb | head -1; git log --oneline -1
