"""Široké pruhy (0,5 m: přechody, šrafované stíny) ze snímku 5 cm jako celé plochy, ne jako osy.

Osová detekce (znaceni5.py) pruh široký 10 bodů láme na kousky. Tady se zvýrazní vše světlé užší než 0,75 m, souvislé skvrny se
obalí nejmenším obdélníkem a nechají se jen ty, které ho vyplňují. Výstup pruhy5.pkl: pole [x, z, dx, dz, délka, šířka, výplň, kontrast].
"""
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np
import shapely
from shapely import STRtree

from spolecne import uloz, vystup
from znaceni5 import orto5

N, PRES = 2560, 160                                      # 128 m a přesah 8 m
_P = {}


def bunka(a):
    x, z = a
    if not _P:
        V = np.array([s[2] for s in vystup("plochy.pkl") if s[0] in ("vozovka", "parkoviste", "trat")], object)
        _P.update(V=V, t=STRtree(V))
    n = N + 2 * PRES
    o = np.array([x - 8., z - 8.])
    k = _P["t"].query(shapely.box(*o, *(o + n / 20)), predicate="intersects")
    if not len(k):
        return []
    im = orto5(o[0], o[1], n)
    if not im.any():
        return []
    m = np.zeros((n, n), np.uint8)
    for i in k:
        g = _P["V"][i]
        cv2.fillPoly(m, [np.round(((np.asarray(c.coords)[:, :2] - o) * 20 - .5) * 16).astype(np.int32) for c in (g.exterior, *g.interiors)], 1, 8, 4)
    g = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (0, 0), 1.1)
    poz = cv2.morphologyEx(g, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
    th = g.astype(np.int16) - poz
    b = ((th > np.maximum(7, .13 * poz)) & (m > 0)).astype(np.uint8)
    b = cv2.morphologyEx(b, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    c, L, st, ce = cv2.connectedComponentsWithStats(b, connectivity=4)
    out = []
    for i in range(1, c):
        pl = st[i, cv2.CC_STAT_AREA]
        if not 90 < pl < 2600:                           # 0,22–6,5 m²
            continue
        x0, y0, w, h = st[i, :4]
        kus = (L[y0:y0 + h, x0:x0 + w] == i).astype(np.uint8)
        K = cv2.findContours(kus, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[-2]
        r = cv2.minAreaRect(max(K, key=len))
        q = cv2.boxPoints(r)
        e0, e1 = q[1] - q[0], q[2] - q[1]
        l0, l1 = np.hypot(*e0) + 1, np.hypot(*e1) + 1
        if l0 < l1:
            e0, l0, l1 = e1, l1, l0
        if not (.60 < l0 / 20 < 9 and .26 < l1 / 20 < .85) or pl / (l0 * l1) < .60:
            continue
        s = np.array(r[0]) + (x0, y0)
        p = o + (s + .5) / 20
        if not (x <= p[0] < x + 128 and z <= p[1] < z + 128):
            continue
        d = e0 / max(np.hypot(*e0), 1e-6)
        f = kus > 0
        bar = im[y0:y0 + h, x0:x0 + w][f].mean(0)
        if bar.max() - bar.min() > 46:                   # barevné věci (auta, kontejnery) nejsou značení
            continue
        out.append((p[0], p[1], d[0], d[1], l0 / 20, l1 / 20, pl / (l0 * l1), float(th[y0:y0 + h, x0:x0 + w][f].mean() / max(poz[y0:y0 + h, x0:x0 + w][f].mean(), 20))))
    return out


def main():
    B = [(x, z) for x in np.arange(-2048, 1436, 128.) for z in np.arange(-1536, 1280, 128.)]
    with Pool(int(os.environ.get("PROC", 2))) as p:
        R = [q for r in p.imap_unordered(bunka, B, chunksize=4) for q in r]
    R = np.array(R)
    uloz("pruhy5.pkl", R)
    print("širokých pruhů", len(R), "délka", np.percentile(R[:, 4], [10, 50, 90]).round(1), "šířka", np.percentile(R[:, 5], [10, 50, 90]).round(2))


if __name__ == "__main__":
    sys.exit(main())
