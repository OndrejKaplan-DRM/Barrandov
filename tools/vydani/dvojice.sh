#!/bin/sh
# Dvojice snímků starého a nového vydání na stejných místech: po každém zásahu do shaderu je projít očima, všechny, ne vzorek.
# STARY=/home/claude/w WEB=/home/claude/w2 sh tools/vydani/dvojice.sh kvalita výstup.jpg [místa.json] [klíče oddělené čárkou]   (stará je vždy vlevo; výchozí je všech 25 míst)
cd "$(dirname "$0")/../.." || exit 1
Q=${1:-usporna}; V=${2:-/tmp/dvojice.jpg}; M=${3:-docs/vykon/mista.json}; S=${STARY:?složka starého vydání}; D=$(mktemp -d)
K=${4:-$(python3 -P -c "import json,sys; print(','.join(m['k'] for m in json.load(open(sys.argv[1]))))" "$M")}
(MISTA=$M W=640 H=360 timeout 1500 node test/snimky.mjs "$Q" "$D/n_" "$K" | cut -c1-600) & (MISTA=$M W=640 H=360 WEB=$S timeout 1500 node test/snimky.mjs "$Q" "$D/o_" "$K" | cut -c1-600) & wait
python3 -P - "$K" "$V" "$D" <<'P'
import sys; from PIL import Image
K,v,d=sys.argv[1].split(','),sys.argv[2],sys.argv[3]
for s in range(0,len(K),8):
    L=K[s:s+8]; W=Image.new('RGB',(1920,270*((len(L)+1)//2)))
    for i,k in enumerate(L):
        for j,p in enumerate('on'): W.paste(Image.open(f'{d}/{p}_{k}.png').convert('RGB').resize((480,270)),(((i%2)*2+j)*480,i//2*270))
    n=v if len(K)<=8 else v.replace('.jpg',f'_{s//8+1}.jpg'); W.save(n,quality=92); print(n,L)
P
rm -rf "$D"
