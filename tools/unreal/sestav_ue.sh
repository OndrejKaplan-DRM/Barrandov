#!/bin/sh
# Projekt pro Unreal Engine ze světa verze 2: data do Zdroj/, zkouška proti náhradnímu modulu, zip.
# sh sestav_ue.sh [cílová složka projektu] ; „tex“ a „lide“ v export_data.py stačí jednou (povrchy, listí, postavy)
set -e
cd "$(dirname "$0")"
export BARRANDOV_UE="${1:-/home/claude/ue/BarrandovUE}"
mkdir -p "$BARRANDOV_UE"
cp -r ../../unreal/BarrandovUE/. "$BARRANDOV_UE/"
python3 export_svet2.py            # povrch, domy s otvory oken, stavby
node export.mjs                    # vybavení ulic, čísla domů, stromy, trať, jízdní řády
node export_vozy.mjs               # auta, autobus, tramvaje, semafory, světla, voda
node export_sit.mjs                # síť ulic a chodníků, zastávky, výšky
[ -f "$BARRANDOV_UE/Zdroj/tex/det_0.jpg" ] || python3 export_data.py tex lide
python3 export_data.py okoli orient
python3 ../../test/ue/zkus.py | tail -12
cd "$BARRANDOV_UE/.." && rm -f BarrandovUE.zip && zip -qr BarrandovUE.zip BarrandovUE -x '*/__pycache__/*' && ls -la BarrandovUE.zip
