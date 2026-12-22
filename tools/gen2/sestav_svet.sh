#!/bin/sh
# Celý přepočet světa od zaměřených ploch po data aplikace (~18 min na dvou jádrech).
# Předpoklad: stažená data, plochy.py, znaceni.py (surové čáry), fasady3.py, barvy.py.
# OD=teren začne výškami kolem uzlů, OD=budovy až domy (když se mění jen domy, vchody a stavby).
# Každý krok píše do vlastního záznamu a při chybě se řetěz zastaví: další kroky by jinak tiše počítaly nad starými daty.
cd "$(dirname "$0")" || exit 1
Z=${TMPDIR:-/tmp}/krok.log
k() {
  echo "== $*"
  "$@" > "$Z" 2>&1
  r=$?
  grep -v Warning "$Z" | tail -"${N:-4}"
  [ $r = 0 ] || [ -n "$MUZE" ] || { echo "KONEC S CHYBOU: $* ($r)"; exit 1; }
}
[ -f "${BARRANDOV_OUT:-/home/claude/barrandov/v2}/uzly/uzly.json" ] || k python3 ../uzly/najdi.py
if [ -z "$OD" ]; then
  N=12 k python3 ../uzly/resic.py       # plochy0.pkl → plochy.pkl (povrch na zemi) a uzly/reseni.pkl
  k python3 znaceni2.py            # čáry a přechody z letecké fotky, srovnané
  k python3 stani.py               # čáry stání podle řad zaparkovaných aut
  k python3 vyska.py
  k python3 koleje.py
fi
if [ "$OD" != budovy ]; then
  k python3 ../uzly/teren.py
  k python3 povrchy.py
  k python3 tin.py vse
  k python3 exp_povrch.py tin
fi
k python3 budovy.py               # okna vynechává podle dveří a vrat z předchozího běhu, proto dvakrát
k python3 vchody2.py
k python3 budovy.py
k python3 vchody2.py
k python3 strecha_veci.py
k python3 rastry.py
k python3 stavby.py
k python3 stromy.py
k python3 ../uzly/site.py
k python3 ../uzly/predmety.py
MUZE=1 N=60 k python3 ../uzly/kontrola.py
k python3 auta_park.py
k python3 pocty.py
(cd /home/claude/barrandov/gen && python3 pack.py | tail -1) || exit 1
echo KONEC
