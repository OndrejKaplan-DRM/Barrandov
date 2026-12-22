"""Drobnosti na plochých střechách: větrací komínky, výlezy, antény, paraboly a vzduchotechnika. Polohy podle osy střechy a zvyklostí panelových domů.

Vstup: budovy.pkl (střechy z budovy.py). Výstup: web/data/strechy_veci.json {druh: [x, y, z, natočení, …]}.
"""
import json
import sys

import numpy as np
import shapely
from shapely import STRtree

from budovy import W_, zem
from spolecne import vystup


def main():
    S = vystup("budovy.pkl")["strechy"]
    P = np.array([s[0] for s in S], object)
    Y = np.array([s[1] for s in S])
    t = STRtree(P)
    O = {k: [] for k in ("komin", "vylez", "antena", "parabola", "vzt")}
    for i, (p, y, b, a) in enumerate(S):
        if p.area < 95:
            continue
        c = p.representative_point()
        h = y - float(zem(c.x, c.y))
        if h < 7 and p.area < 500:
            continue
        r = np.random.RandomState((b * 13 + i) % 2**31)
        q = np.array(p.minimum_rotated_rectangle.exterior.coords)[:4]
        e0, e1 = q[1] - q[0], q[2] - q[1]
        if np.hypot(*e0) < np.hypot(*e1):
            e0, e1 = e1, e0
        L, W = np.hypot(*e0), np.hypot(*e1)
        u, v, m = e0 / L, e1 / W, q.mean(0)
        vn = p.buffer(-.7)
        if vn.is_empty:
            continue
        uhel = float(np.arctan2(-u[1], u[0]))

        def volno(x, z, rr=.5):
            d = shapely.Point(x, z)
            if not vn.contains(d):
                return False
            j = t.query(d.buffer(rr), predicate="intersects")
            return not (Y[j] > y + .35).any()

        def dej(druh, s, w, uh=None, rr=.5):
            x, z = m + u * s + v * w
            if volno(x, z, rr):
                O[druh] += [round(float(x), 2), round(float(y), 2), round(float(z), 2), round(uhel if uh is None else uh, 2)]
                return True
            return False
        if h > 7 and a:
            s = -L / 2 + r.uniform(1.8, 3.2)
            k = 0
            while s < L / 2 - 1.5:                       # dvojice odvětrání jader
                dej("komin", s, -W * .13 + r.uniform(-.2, .2))
                dej("komin", s + r.uniform(.8, 1.4), W * .13 + r.uniform(-.2, .2))
                if k % 3 == 1:
                    dej("vylez", s + 2.6, r.uniform(-.08, .08) * W, rr=.9)
                if r.rand() < (.30 if h > 15 else .18):
                    dej("antena", s + 1.9, r.uniform(-.3, .3) * W)
                if r.rand() < .22:
                    dej("parabola", s + 3.1, r.uniform(-.34, .34) * W, float(np.pi * 1.5 + r.uniform(-.35, .35)))
                s += r.uniform(5.4, 7.4)
                k += 1
        if p.area > 420 and (h < 14 or r.rand() < .3):       # obchody, školy, haly: jednotky vzduchotechniky
            for _ in range(int(min(9, p.area / 260))):
                dej("vzt", r.uniform(-.42, .42) * L, r.uniform(-.38, .38) * W, rr=1.6)
    json.dump(O, open(W_ + "strechy_veci.json", "w"), separators=(",", ":"))
    print({k: len(v) // 4 for k, v in O.items()})


if __name__ == "__main__":
    sys.exit(main())
