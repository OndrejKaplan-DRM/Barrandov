#!/bin/sh
# Celý přepočet světa od zaměřených ploch po data aplikace (~20 min na dvou jádrech).
# Předpoklad: stažená data, plochy.py, znaceni2.py, fasady3.py, barvy.py. Volba „uzly“ přeskočí výpočet trati a barev.
set -e
cd "$(dirname "$0")"
k() { echo "== $*"; "$@" 2>&1 | grep -v Warning | tail -"${N:-3}"; }
[ -f "${BARRANDOV_OUT:-/home/claude/barrandov/v2}/uzly/uzly.json" ] || k python3 ../uzly/najdi.py
k python3 ../uzly/resic.py       # plochy0.pkl → plochy.pkl (povrch na zemi) a uzly/reseni.pkl
k python3 vyska.py
k python3 koleje.py
k python3 ../uzly/teren.py
k python3 povrchy.py
k python3 tin.py vse
k python3 exp_povrch.py tin
k python3 budovy.py               # okna vynechává podle dveří a vrat z předchozího běhu
k python3 vchody2.py
k python3 strecha_veci.py
k python3 rastry.py
k python3 stavby.py
k python3 stromy.py
k python3 ../uzly/site.py
k python3 ../uzly/predmety.py
k python3 ../uzly/kontrola.py
k python3 auta_strecha.py
k python3 pocty.py
(cd /home/claude/barrandov/gen && python3 pack.py | tail -1)
echo KONEC
