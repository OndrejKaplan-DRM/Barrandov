"""Zahradní bazény ze snímku 5 cm → bazeny.json [[x, n, délka, šířka, úhel, kruh, kryt]].

Bazén je souvislá modrá až tyrkysová plocha 7–75 m² pravidelného tvaru (obdélník nebo kruh) na zahradě, ne vyšší než zakrytý bazén. Modrá auta, plachty na
staveništi a modré střechy vyřadí okolí (zahrada u rodinného domu), výška a rozpoznaná auta. Zapisuje je do objekty.json hriste.py.
"""
import sys

import cv2
import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely import STRtree

import znaceni5 as Z5
from dvory import auta
from spolecne import DATA, X0, Z0, Z1, uloz_json, vystup

K, D = .2, 1024


def main():
    from domy_dnes import povrch
    V = np.subtract(*povrch())
    S = vystup("plochy0.pkl")
    P = np.array([s[2] for s in S if s[0] in ("trava", "zpevnena")], object)
    t = STRtree(P)
    dum = np.array([s[2] for s in S if s[0] == "dum" and 45 < s[2].area < 420], object)
    td = STRtree(dum)
    velke = STRtree([s[2] for s in S if s[0] == "dum" and s[2].area > 900])
    ta = cKDTree(auta()[0])
    out, nah = [], []
    # jarní snímek 5 cm má přesné obrysy, ale polovina bazénů je na něm ještě zakrytá nebo složená; zbytek dodá letní snímek 10 cm
    zdroje = [("orto5/d_%d_%d.jpg", Z5.X05, Z5.Z05), ("orto10/l_%d_%d.jpg", -1843.2, -1228.8)]
    for vzor, ox, oz, i, j in [(v, a, b, i, j) for v, a, b in zdroje for j in range(int((Z0 - b) // 204.8), int((Z1 - b) // 204.8) + 1) for i in range(0, int((1240 - a) // 204.8) + 1)]:
        a = cv2.imread(DATA + vzor % (i, j)) if j >= 0 else None
        if a is not None:
            L = cv2.cvtColor(cv2.medianBlur(cv2.resize(a, (D, D), interpolation=cv2.INTER_AREA), 3), cv2.COLOR_BGR2LAB).astype(np.float32)
            l, u, v = L[..., 0] / 2.55, L[..., 1] - 128, L[..., 2] - 128
            m = ((v < -7) & (u < 4) & (l > 40) | (u < -9) & (v < 1) & (l > 45)).astype(np.uint8)
            m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            H, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            for h in H:
                p = cv2.contourArea(h) * K * K
                if not 6 < p < 75:
                    continue
                (cx, cy), (w, d), uh = cv2.minAreaRect(h)
                w, d = (w + 1) * K, (d + 1) * K
                _, r = cv2.minEnclosingCircle(h)
                kruh = p / (np.pi * (r * K) ** 2) > .80 and min(w, d) / max(w, d) > .84
                if not kruh and p / (w * d) < .74 or max(w, d) > 14 or min(w, d) < 2.1 or max(w, d) / min(w, d) > 3.6:
                    continue
                x, z = ox + i * 204.8 + (cx + .5) * K, oz + j * 204.8 + (cy + .5) * K
                q = shapely.Point(x, z)
                if not (len(t.query(q, predicate="within")) and len(td.query(q, predicate="dwithin", distance=32))) or len(velke.query(q, predicate="dwithin", distance=25)):
                    continue
                if ta.query((x, z))[0] < 3.2 or any(abs(x - a_) < 4 and abs(z - b_) < 4 for a_, b_ in nah):
                    continue
                vy = float(np.median(V[int((z - Z0) * 2) - 1:int((z - Z0) * 2) + 2, int((x - X0) * 2) - 1:int((x - X0) * 2) + 2]))
                if vy > 1.7:
                    continue
                if w < d:
                    w, d, uh = d, w, uh + 90
                me = np.zeros(m.shape, np.uint8)
                cv2.drawContours(me, [h], -1, 1, -1)
                jas, zr = float(l[me > 0].mean()), float(l[me > 0].std())
                out.append([round(x, 2), round(-z, 2), round(w, 1), round(d, 1), round(float(-np.radians(uh) % np.pi), 3), int(kruh), int(zr < 2.2 and jas < 55), round(max(vy, 0), 2)])
                nah.append((x, z))
    uloz_json("bazeny.json", out)
    print("bazénů", len(out), "kruhových", sum(q[5] for q in out))
    if "-n" in sys.argv:
        I = []
        for x, z in nah[:60]:
            a = cv2.resize(Z5.orto5(x - 9, z - 9, 360), (180, 180), interpolation=cv2.INTER_AREA)
            cv2.putText(a, "%d,%d" % (x, z), (3, 11), 0, .35, (0, 255, 255), 1, 16)
            I.append(a)
        while len(I) % 10:
            I.append(np.zeros((180, 180, 3), np.uint8))
        cv2.imwrite("/tmp/baz.jpg", np.vstack([np.hstack(I[k:k + 10]) for k in range(0, len(I), 10)]), [1, 85])


if __name__ == "__main__":
    sys.exit(main())
