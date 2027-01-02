#!/bin/sh
# Zkoušky nad složkou stránky: WEB=/home/claude/w2 sh tools/vydani/zkousky.sh [jména zkoušek]; bez jmen všechny, které rozhodují o vydání
# Pouštět nad hotovou složkou (po tools/sestav.py), ne nad pracovní: verze 2.5.0 vyšla s daty přepočtenými až po zkouškách.
cd "$(dirname "$0")/../.." || exit 1
[ $# -gt 0 ] || set -- vyska vrstvy chodec hra srazky venceni kvality rezimy odkaz nahravky expozice mereni vykon shoda
zle=0
for t in "$@"; do s=$(date +%s); timeout 2400 node "test/$t.mjs" > "/tmp/zk_$t.log" 2>&1; r=$?; [ $r = 0 ] && grep -q '^✗' "/tmp/zk_$t.log" && r=chyba; [ $r = 0 ] || zle=1; echo "$t rc=$r $(( $(date +%s)-s )) s"; done
echo "HOTOVO zle=$zle"; exit $zle
