"""Mřížka výřezů nálezů: snímek 5 cm (bez listí), přes něj obrysy ploch modelu a značka nálezu.

python3 nahled.py výstup.jpg sonda "druh nálezu" [kolik=12] [polovina=14] [přeskočit=0]   nebo   nahled.py výstup.jpg mista polovina x z [x z …]"""
import json
import os
import sys

import cv2
import numpy as np
import shapely
from shapely import STRtree

from zaklad import HRANICE, SONDY, Svet, vystup

import znaceni5 as Z5  # noqa: E402

BARVA = dict(vozovka=(60, 60, 255), parkoviste=(255, 60, 255), chodnik=(0, 220, 255), zpevnena=(0, 160, 255), trava=(60, 220, 60), trat=(255, 200, 0), dum=(255, 255, 255), stavba=(200, 200, 200), les=(0, 120, 0),
             hriste=(255, 255, 0), pole=(0, 200, 160), voda=(255, 120, 0), zeleznice=(180, 120, 60))
S = Svet()
PL = vystup(os.environ.get("PLOCHY", "plochy.pkl"))
P = np.array([p for _, _, p in PL], object)
K = [k for k, _, _ in PL]
T = STRtree(P)
ZN = vystup("znaceni.pkl")
ZT = STRtree(np.array([p[1] for p in ZN], object))


def vyrez(x, z, h, popis="", smer=None, px=440):
    n = int(2 * h * 20)
    a = Z5.orto5(x - h, z - h, n)
    a = cv2.resize(a, (px, px), interpolation=cv2.INTER_AREA if n > px else cv2.INTER_CUBIC)
    m = px / (2 * h)
    b = a.copy()
    r = shapely.box(x - h, z - h, x + h, z + h)
    for i in ZT.query(r):
        cv2.fillPoly(b, [np.round((np.asarray(q.coords) - (x - h, z - h)) * m * 8).astype(np.int32) for q in [ZN[i][1].exterior, *ZN[i][1].interiors]], (120, 255, 120), cv2.LINE_AA, 3)
    a = cv2.addWeighted(a, .55, b, .45, 0)
    for i in T.query(r):
        for q in [P[i].exterior, *P[i].interiors]:
            cv2.polylines(a, [np.round((np.asarray(q.coords) - (x - h, z - h)) * m * 8).astype(np.int32)], True, BARVA.get(K[i], (0, 0, 0)), 1, cv2.LINE_AA, 3)
    c = px // 2
    cv2.circle(a, (c, c), 9, (0, 0, 255), 2, cv2.LINE_AA)
    if smer is not None:
        s = np.array(smer) / max(np.hypot(*smer), 1e-6) * 26
        cv2.arrowedLine(a, (c, c), (int(c + s[0]), int(c + s[1])), (0, 0, 255), 2, cv2.LINE_AA)
    for k, t in enumerate(["%.0f, %.0f" % (x, z), popis[:58]]):
        cv2.putText(a, t, (5, 15 + 15 * k), 0, .42, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(a, t, (5, 15 + 15 * k), 0, .42, (0, 255, 255), 1, cv2.LINE_AA)
    return a


def main():
    if sys.argv[2] == "mista":
        h = float(sys.argv[3])
        V = [vyrez(*p, h) for p in np.array(list(map(float, sys.argv[4:]))).reshape(-1, 2)]
    else:
        kolik, h, od = int((sys.argv[4:] + [12])[0]), float((sys.argv[5:] + [14])[0]), int((sys.argv[6:] + [0])[0])
        N = [n for n in json.load(open(SONDY + sys.argv[2] + ".json", encoding="utf-8")) if n["druh"] == sys.argv[3] and n["x"] < HRANICE]
        N.sort(key=lambda n: -abs(n["hodnota"]))
        V = [vyrez(n["x"], n["z"], h, n["popis"], n["smer"]) for n in N[od:od + kolik]]
    s = min(4, len(V))
    V += [np.zeros_like(V[0])] * (-len(V) % s)
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(V[i:i + s]) for i in range(0, len(V), s)]), [1, 86])


if __name__ == "__main__":
    main()
