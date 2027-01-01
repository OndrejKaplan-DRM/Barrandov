"""Kde terén prochází zdí místo toho, aby u ní končil: trojúhelníky sítě pak tvoří „zuby“ po obou stranách.

python3 tools/sondy/zuby.py [výpis míst]   → součet metrů zdí se zuby a místa podle délky; zdi uloží stavby.py (stavby_zdi.pkl), síť tin.py
Zeď dělí dva různě vysoké povrchy: 2,4 m od ní se liší o víc než 1,2 m, ale 0,8 m od ní skoro ne = síť o zdi neví.
"""
import os
import sys

import numpy as np
import shapely
from shapely.geometry import LineString

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", q) for q in ("gen2", "uzly")]
from povrch_tin import PovrchTin  # noqa: E402
from spolecne import vystup  # noqa: E402


def body():
    T, out = PovrchTin(), []
    for k, (P, d, n, druh) in enumerate(vystup("stavby_zdi.pkl")):
        if len(P) < 2 or np.median(n - d) < 1. or druh not in ("beton", "kamen", "cihla", "kostky", "omitka"):
            continue
        l = LineString(P)
        if l.length < 1.5:
            continue
        s = np.arange(.5, l.length, 1.)
        q = shapely.get_coordinates(shapely.line_interpolate_point(l, s))
        r = shapely.get_coordinates(shapely.line_interpolate_point(l, np.minimum(s + .4, l.length))) - shapely.get_coordinates(shapely.line_interpolate_point(l, s - .4))
        m = np.c_[-r[:, 1], r[:, 0]] / np.maximum(np.hypot(*r.T), 1e-9)[:, None]
        h = {e: T.vyska(*(q + m * e).T) for e in (-2.4, -.8, .8, 2.4)}
        D, b = h[2.4] - h[-2.4], h[.8] - h[-.8]
        nah = np.interp(s, shapely.line_locate_point(l, shapely.points(P)), n)
        z = (np.abs(D) > 1.2) & (np.abs(b) < .5 * np.abs(D)) & (np.maximum(h[2.4], h[-2.4]) < nah + 1.5)
        out.append((k, q, z, l))
    return out


def main():
    B = body()
    d = [(int(z.sum()), k, q[z].mean(0).round().astype(int).tolist()) for k, q, z, _ in B if z.any()]
    print("zdí", len(B), "metrů se zuby", sum(a[0] for a in d), "z", sum(len(z) for _, _, z, _ in B))
    for a in sorted(d, reverse=True)[:int(sys.argv[1]) if len(sys.argv) > 1 else 15]:
        print(*a)


if __name__ == "__main__":
    main()
