"""Brány a branky v plotech: sloupky, rámy a křídla podle šířky; brána, kterou vede cesta nebo ulice, je otevřená dovnitř.

Místa jsou z brany.pkl (pristupy.py): čáry „vjezd“ technické mapy, branky z OpenStreetMap a průchody cest plotem.
"""
import os

import numpy as np
import shapely
from shapely import STRtree

from spolecne import OUT, vystup

BARVY = (((88, 112, 94), "pletivo"), ((70, 72, 74), "tyce"), ((92, 100, 94), "tyce"), ((112, 84, 58), "drevo"), ((58, 62, 66), "tyce"))


def nacti():
    return vystup("brany.pkl") if os.path.exists(OUT + "brany.pkl") else []


def vyrezy(B):
    """Kde má plot mezeru: brány, které technická mapa sama nevynechala."""
    return [shapely.LineString([g["a"], g["b"]]).buffer(.10, cap_style="flat") for g in B]


def kridlo(S, p, d, w, h, barva, druh, y):
    """Křídlo z rámu a výplně: od závěsu p směrem d, šířka w, výška h nad y."""
    G = S.G
    q = p + d * w
    f = lambda c, v: [c[0], y + v, c[1]]
    G.b(barva, "kov")
    G.trubka([f(p, .08), f(p, h), f(q, h), f(q, .08), f(p, .08)], .022, 5)
    if druh == "drevo":
        n = max(2, int(w / .13))
        for k in range(n):
            c = p + d * w * (k + .5) / n
            G.b(barva, "drevo").kvadr([c[0], y + .10, c[1]], d, w / n * .82, h - .16, .025)
        return
    S.plot(np.array([p, q]), h, druh, barva, y=lambda x, z: np.full(len(x), y), sloupky=False)
    G.b(barva, "kov").trubka([f(p, h * .5), f(q, h * .5)], .014, 5)


def postav(S):
    """S = modul stavby (sběrač G, zem, plot, prekazka)."""
    B = nacti()
    if not B:
        return
    plochy = vystup("plochy.pkl")
    V = STRtree(np.array([p for d, _, p in plochy if d in ("vozovka", "chodnik", "parkoviste")], object))
    G = S.G
    st = dict(branek=0, vrat=0, otevrenych=0)
    for g in B:
        a, b = np.asarray(g["a"], float), np.asarray(g["b"], float)
        w = float(np.hypot(*(b - a)))
        if w < .7:
            continue
        d = (b - a) / w
        n = np.array([-d[1], d[0]])
        m = (a + b) / 2
        u, v = (shapely.distance(shapely.Point(m + n * s * 1.5), V.geometries[V.nearest(shapely.Point(m + n * s * 1.5))]) for s in (1, -1))
        dovn = -n if u < v else n                        # dovnitř = od ulice
        r = int(abs(m[0] * 13 + m[1] * 7)) % 97
        barva, druh = BARVY[r % len(BARVY)] if w < 6 else BARVY[r % 2]
        h = 1.45 + (r % 3) * .1
        y = float(np.median(S.zem(*np.array([a, m, b]).T))) + .10
        velka = w > 1.75
        with S.zblizka():
            for p in (a, b):                             # sloupky
                yy = float(S.zem(p[0], p[1]))
                if velka and r % 5 == 0:
                    G.b((168, 150, 132), "cihla").kvadr([p[0], yy - .3, p[1]], d, .34, h + .45, .34)
                    G.b((176, 172, 162), "beton").kvadr([p[0], yy + h + .15, p[1]], d, .42, .07, .42)
                else:
                    k = .10 if velka else .07
                    G.b(tuple(int(c * .8) for c in barva), "kov").kvadr([p[0], yy - .3, p[1]], d, k, h + .42, k)
            uh = np.radians(96 if g["otevreno"] else 0)
            o = .19 if velka and r % 5 == 0 else .06
            K = [(a + d * o, d, w / 2 - o - .02), (b - d * o, -d, w / 2 - o - .02)] if velka else [(a + d * o, d, w - 2 * o)]
            for p, e, s in K:
                if s < .3:
                    continue
                e = e * np.cos(uh) + dovn * np.sin(uh)
                kridlo(S, p, e / np.hypot(*e), s, h, barva, druh, y)
            if not velka and r % 2:                      # schránka na sloupku branky
                p = a - d * .02 - dovn * .12
                G.b((64, 68, 72), "kov").kvadr([p[0], y + .95, p[1]], d, .28, .34, .12)
        st["vrat" if velka else "branek"] += 1
        st["otevrenych"] += g["otevreno"]
    print("brány v plotech:", st)
