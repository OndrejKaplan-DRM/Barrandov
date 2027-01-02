#!/bin/sh
# Záloha mezivýsledků přepočtu světa ($BARRANDOV/v2) do větve `mezivysledky`: jeden commit, přepisuje se. Bez surových čtení a starých variant.
# sh tools/vydani/zaloha_mezi.sh        (asi 15 minut; pustit po každém větším přepočtu, jinak se musí číst fasády a plochy znovu)
set -e
R=$(cd "$(dirname "$0")/../.." && pwd); V=${BARRANDOV:-/home/claude/barrandov}/v2; C=${1:-/home/claude/mezi}
rm -rf "$C"; mkdir -p "$C"; cd "$V"
tar -c --exclude='*surove.pkl' --exclude='fasady3_*' --exclude='plochy0_*' --exclude='plochy_zk.pkl' --exclude='plochy_tm.pkl' --exclude='stavby_sit.pkl' \
  --exclude='orto_*.npy' --exclude='dlazba_rastr.npy' --exclude='povrch05.npy' --exclude='stopa25.npy' --exclude='vyska0.npy' --exclude='auta0_v1.bin' --exclude='okolni_v1.bin' \
  --exclude='./tin' --exclude='__pycache__' . | xz -T2 -4 | split -b 90M - "$C/v2.tar.xz."
cd "$C"
cat > README.md <<T
# Mezivýsledky přepočtu světa
Záloha složky \`v2\` (čtení fasád, plochy, výšky, značení, uzly, skály, koruny) z $(date +%F), ke světu verze $(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' "$R/package.json"). Díky ní jde pokračovat bez několikahodinového čtení snímků.

    cat v2.tar.xz.* | xz -d | tar -x -C /home/claude/barrandov/v2

Chybí jen to, co se dopočítá (\`tin\`, \`stavby_sit.pkl\`, spojené ortofoto, surové čáry značení). Stažené podklady popisuje \`docs/PODKLADY.md\` ve větvi \`main\`.
Větev má vždy jediný commit a přepisuje se. Licence dat: \`CREDITS.md\` ve větvi \`main\`.
T
sh "$R/tools/vydani/vetev.sh" "$C" mezivysledky "Záloha mezivýsledků $(date +%F' '%H:%M)"
