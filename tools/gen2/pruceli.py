"""Popis celého průčelí v jeho vlastních souřadnicích → zápisy jednotlivých stěn pro tabulku fasady_rucne.RUCNI.

Dům v 3D modelu města je rozsekaný na desítky stěn, ale oko čte průčelí vcelku. Popis se proto píše tak, jak ho ukáže
„tools/sondy/dvojice.py výstup.jpg pruceli x z azimut šířka y0 y1 dům“: vodorovně metry od středu (doprava), svisle výška scény. Rozdělení na stěny,
posun pater a vodorovné řezy v místech, kde se pod sebou střídají jiná okna, dopočítá zapisy().
"""
import os
import pickle

import numpy as np

from spolecne import DATA, O


def zapisy(dum, x, z, az, F, okna=(), balkony=(), barvy=(), P=3., mez=11., odchylka=.88, hloubka=None, vrsek=-99.):
    """F = výšky podlah; okna (u od, u do, horní a dolní podlaha[, výška parapetu a nadpraží nad podlahou]);
    balkony (u od, u do, horní podlaha, barvy zábradlí odshora); barvy (u od, u do, y od, y do, barva), pozdější překryje dřívější.
    vrsek = stěny, které končí níž, popis vynechá (podnož s vlastním průčelím)."""
    f = DATA + "fas/%d.pkl" % dum
    if not os.path.exists(f):
        return {}
    with open(f, "rb") as q:
        W = pickle.load(q)["walls"]
    a = np.radians(az)
    n, ex = np.array([np.sin(a), -np.cos(a)]), np.array([-np.cos(a), -np.sin(a)])
    F = sorted(F, reverse=True)
    out = {}
    for i, w in enumerate(W):
        if w["area"] < mez or w["z1"] - 300 < vrsek or w["n"][0] * n[0] - w["n"][1] * n[1] < odchylka:
            continue
        t = w["tri"].reshape(-1, 3)
        q = np.c_[t[:, 0] - O[0] - x, O[1] - t[:, 1] - z]
        u, d = q @ ex, float((q @ n).mean())
        if hloubka is not None and not hloubka[0] <= d <= hloubka[1]:
            continue
        u0, u1, y0, y1 = float(u.min()), float(u.max()), w["z0"] - 300, w["z1"] - 300

        def usek(p, r):
            """Část úseku na této stěně, když na ní leží většina."""
            c, e = max(p, u0 + .05), min(r, u1 - .05)
            return (c - u0, e - u0) if e - c > .55 * (r - p) and e - c > .3 else None
        patra = {}                                       # podlaha → [(x od, x do, horní, dolní hrana) | (x od, x do, barva)]
        for p, r, fh, fd, *v in okna:
            s = usek(p, r)
            sill, nadpr = v or (1.1, 2.45)
            for y in F if s else ():
                if fd - .1 <= y <= fh + .1 and y + nadpr < y1 - .05 and y + sill > y0 + .15:
                    patra.setdefault(y, []).append((*s, y1 - y - nadpr, y1 - y - sill))
        for p, r, fh, b in balkony:
            s = usek(p, r)
            for y, c in zip([y for y in F if y <= fh + .1], b) if s else ():
                if y + .9 < y1 and y > y0 - .4:
                    patra.setdefault(y, []).append((*s, c))
        yp = (y1 - F[0]) % P
        rezy, dil, o, lod = [], [], [], {}
        for y in F:
            nove = patra.get(y, [])
            jine = any(min(g[1], h[1]) - max(g[0], h[0]) > .02 and (len(g) != len(h) or abs(g[0] - h[0]) + abs(g[1] - h[1]) > .12 or len(g) == 4 and abs((g[2] - g[3]) - (h[2] - h[3])) > .1)
                       for g in nove for h in dil)
            if jine:                                     # jiné okno ve stejném sloupci: stěna se tu rozřízne
                rezy.append(y1 - y - P + .12)
                dil = []
            dil += nove
            for g in nove:
                if len(g) == 4:
                    o.append(g)
                else:
                    lod.setdefault((g[0], g[1], len(rezy)), []).append((int(round((y1 - y - yp) / P)), g[2]))
        L = []
        for (c, e, _), v in lod.items():
            k0, k1 = min(k for k, _ in v), max(k for k, _ in v)
            po = dict(v)
            L.append((c, e, k0, k1, [po.get(k, v[0][1]) for k in range(k0, k1 + 1)]))
        b = [(c - u0, e - u0, y1 - h, y1 - g, barva) for c, e, g, h, barva in barvy if min(e, u1) - max(c, u0) > .1 and min(h, y1) - max(g, y0) > .1]
        out[dum, i] = dict(P=P, yp=yp, rezy=tuple(rezy), barvy=b, okna=o, lod=L)
    return out


def barva_steny(dum, barva, podminka, mez=6.):
    """Barva pro tabulku BARVY všem stěnám domu, jejichž střed (x, z) a výška horní hrany splní podmínku: díl domu v jiné barvě než zbytek."""
    f = DATA + "fas/%d.pkl" % dum
    if not os.path.exists(f):
        return {}
    with open(f, "rb") as q:
        W = pickle.load(q)["walls"]
    c = [w["tri"].reshape(-1, 3).mean(0) for w in W]
    return {(dum, i): [(0, 99, -9, 99, barva)] for i, w in enumerate(W) if w["area"] > mez and podminka(c[i][0] - O[0], O[1] - c[i][1], w["z1"] - 300)}
