#!/bin/sh
# Celý přepočet světa od zaměřených ploch po data aplikace (~15 min na dvou jádrech). Předpoklad: stažená data a hotové koleje.py, znaceni2.py, fasady3.py.
set -e
cd "$(dirname "$0")"
python3 povrchy.py
python3 tin.py vse
python3 exp_povrch.py tin
python3 rastry.py
python3 stavby.py
python3 stromy.py
(cd /home/claude/barrandov/gen && python3 pack.py)
echo KONEC
