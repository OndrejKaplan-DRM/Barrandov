"""Hledání v zásobníku fotek (větev `fotky`, popis ulice.csv): podmínky název=hodnota, rozsah název=od..do, text stačí začátek.

python3 -P tools/fotky/hledej.py ulice=Tréglova pocasi=zatazeno             vypíše nalezené
python3 -P tools/fotky/hledej.py zastavka=Poliklinika mesic=10..11 ostrost=200..9999 razeni=ostrost list=/tmp/v.jpg   složí i mřížku
python3 -P tools/fotky/hledej.py blizko=128,-166,40 vse=1                  do 40 m od místa scény, i snímky, které nejsou stažené (stáhne je foto.py)
"""
import csv
import math
import os
import sys

FOTKY = os.environ.get("BARRANDOV_FOTKY", "/home/claude/fotky_vetev")


def sedi(r, k, v):
    if k == "blizko":
        x, z, d = map(float, v.split(","))
        return math.hypot(float(r["x"]) - x, float(r["z"]) - z) <= d
    if k not in r:
        sys.exit("neznámý sloupec %s; jsou: %s" % (k, " ".join(r)))
    if ".." in v:
        a, b = v.split("..")
        return bool(r[k]) and float(a) <= float(r[k]) <= float(b)
    if k == "domy_v_zaberu":
        return v in r[k].split()
    return r[k].lower().startswith(v.lower())


def main():
    a = dict(t.split("=", 1) for t in sys.argv[1:] if "=" in t)
    if not a:
        sys.exit(__doc__)
    vystup, razeni, vse, kolik = a.pop("list", ""), a.pop("razeni", ""), a.pop("vse", ""), int(a.pop("kolik", 24))
    with open(FOTKY + "/ulice.csv", encoding="utf-8") as f:
        v = [r for r in csv.DictReader(f, delimiter=";") if (r["soubor"] or vse) and all(sedi(r, k, h) for k, h in a.items())]
    if razeni:
        v.sort(key=lambda r: -float(r[razeni] or 0))
    for r in v[:kolik]:
        print(r["id"][:8], r["datum"], r["cas"], "x%s z%s az%s" % (r["x"], r["z"], r["azimut"]), r["ulice"] or "-", r["zastavka"] or "-", r["pocasi"], "domy", r["domy_v_zaberu"] or "-", r["soubor"] or "(nestaženo)")
    print("celkem", len(v))
    if vystup and v:
        import cv2
        import numpy as np
        m = [cv2.resize(cv2.imread(FOTKY + "/" + r["soubor"]), (640, 480), interpolation=cv2.INTER_AREA) for r in v[:kolik] if r["soubor"]]
        for o, r in zip(m, (r for r in v[:kolik] if r["soubor"])):
            cv2.putText(o, "%s %s" % (r["id"][:8], r["datum"]), (8, 22), 0, .6, (0, 255, 255), 2, cv2.LINE_AA)
        while len(m) % 3:
            m.append(np.zeros_like(m[0]))
        if not cv2.imwrite(vystup, np.vstack([np.hstack(m[i:i + 3]) for i in range(0, len(m), 3)]), [1, 85]):
            sys.exit("nejde zapsat " + vystup)


if __name__ == "__main__":
    main()
