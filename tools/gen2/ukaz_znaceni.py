"""Kontrola: značení přes ortofoto. python3 ukaz_znaceni.py výstup.jpg x,z,polovina …"""
import sys

import cv2
import numpy as np
import shapely
from shapely import STRtree

from kresli_plochy import orto
from spolecne import vystup

Z = vystup("znaceni.pkl")
G = [z[1] for z in Z]
t = STRtree(G)
R = []
for a in sys.argv[2:]:
    cx, cz, h = map(float, a.split(","))
    px = 640
    o = orto(cx, cz, h, px, "z")
    b = (o * .55).astype(np.uint8)
    s = px / (2 * h)
    for j in t.query(shapely.box(cx - h, cz - h, cx + h, cz + h)):
        c = np.round((np.array(G[j].exterior.coords) - (cx - h, cz - h)) * s * 16).astype(np.int32)
        cv2.fillPoly(b, [c], {"bila": (255, 255, 255), "zluta": (0, 220, 255), "modra": (255, 120, 0)}[Z[j][0]], cv2.LINE_AA, 4)
    R.append(np.vstack([o, b]))
cv2.imwrite(sys.argv[1], np.hstack(R), [1, 86])
