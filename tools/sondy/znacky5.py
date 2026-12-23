"""Kontrola značení proti snímku 5 cm: vlevo snímek, vpravo přes něj čáry, zebry a šipky modelu.

python3 znacky5.py výstup.jpg polovina x z [x z …]"""
import sys

import cv2
import numpy as np
import shapely
from shapely import STRtree

from zaklad import vystup

import znaceni5 as Z5  # noqa: E402  (gen2 je v cestě přes zaklad)

BAR = {"svetla": (200, 200, 200), "bila": (80, 255, 80), "zluta": (0, 200, 255), "modra": (255, 120, 0)}


def main():
    h = float(sys.argv[2])
    P = np.array(list(map(float, sys.argv[3:]))).reshape(-1, 2)
    Z = vystup("znaceni.pkl")
    g = np.array([p for _, p in Z], object)
    t = STRtree(g)
    R = []
    n = int(2 * h * 20)
    for x, z in P:
        a = Z5.orto5(x - h, z - h, n)
        b = a.copy()
        v = a.copy()
        for i in t.query(shapely.box(x - h, z - h, x + h, z + h)):
            q = [np.round((np.asarray(r.coords) - (x - h, z - h)) * 20 * 8).astype(np.int32) for r in [g[i].exterior, *g[i].interiors]]
            cv2.fillPoly(v, q, BAR[Z[i][0]], cv2.LINE_AA, 3)
        b = cv2.addWeighted(b, .45, v, .55, 0)
        m = np.hstack([a, b])
        k = min(1., 1500 / m.shape[1])
        m = cv2.resize(m, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        cv2.putText(m, "%d, %d" % (x, z), (6, 18), 0, .55, (0, 255, 255), 2)
        R.append(m)
    cv2.imwrite(sys.argv[1], np.vstack(R), [1, 88])


main()
