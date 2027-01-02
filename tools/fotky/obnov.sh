#!/bin/sh
# Fotky z větve `fotky` do pracovní složky, aby je našly foto.py, faze.py a hledej.py (asi 350 MB): sh tools/fotky/obnov.sh
set -e
R=$(cd "$(dirname "$0")/../.." && pwd); F=${BARRANDOV_FOTKY:-/home/claude/fotky_vetev}; P=${BARRANDOV_DATA:-/home/claude/barrandov/data}/panoramax
[ -f "$F/ulice.csv" ] || git clone -q --depth 1 --branch fotky "$(git -C "$R" remote get-url origin)" "$F"
mkdir -p "$P"; [ -e "$P/sd" ] || ln -s "$F/ulice" "$P/sd"; [ -e "$P/p.pkl" ] || cp "$F/p.pkl" "$P/p.pkl"
echo "fotek $(ls "$F/ulice" | wc -l), fasád $(ls "$F/fasady" | grep -c webp), složka $F"
