"""Stěny volného přízemí (průchody, podloubí, výklenky) jako skutečné fasády domu: stejná omítka, sokl, okna a výklady.

Volá budovy.py po vyřezání otvorů; strop, sloupy, světla a ostění kreslí stavby_uzly.py.
"""
import json
import os

import numpy as np
import shapely
from shapely import STRtree

WEB = "/home/claude/barrandov/web/data/"


def useky_sten(v):
    """Plné úseky obrysu volného přízemí: [(a, b, normála do průchodu)]."""
    f = max(shapely.get_parts(v["plocha"]), key=lambda g: g.area)
    hr = shapely.union_all([shapely.LineString(h) for h in v["hrany"]])
    z = shapely.difference(f.exterior, hr.buffer(.09))
    z = shapely.line_merge(z) if z.geom_type == "MultiLineString" else z
    o = []
    for l in shapely.get_parts(z):
        if l.geom_type != "LineString" or l.length < .12:
            continue
        P = shapely.get_coordinates(l)
        for a, b in zip(P[:-1], P[1:]):
            L = float(np.hypot(*(b - a)))
            if L < .05:
                continue
            d = (b - a) / L
            n = np.array([-d[1], d[0]])
            if not f.contains(shapely.Point((a + b) / 2 + n * .05)):
                n = -n
            o.append((a, b, n))
    return f, o


def zadni_stena(v, f, useky, vchody=None):
    """Úsek pro provozní dveře výklenku bez adresního vchodu: dlouhý a proti otevřené hraně."""
    if v["druh"] not in ("vyklenek", "podloubi") or v["druh"] == "podloubi" and v["obrys"].area > 160:
        return None
    if vchody is not None and len(vchody.query(f, predicate="dwithin", distance=1.2)):
        return None
    m = shapely.get_coordinates(max((shapely.LineString(h) for h in v["hrany"]), key=lambda l: l.length).interpolate(.5, normalized=True))[0]
    nej = None
    for i, (a, b, n) in enumerate(useky):
        L = float(np.hypot(*(b - a)))
        if L < 1.25:
            continue
        s = m - (a + b) / 2
        sk = min(L, 5) + 2.5 * float(s @ n) / (np.hypot(*s) + 1e-6)
        if nej is None or sk > nej[0]:
            nej = (sk, i)
    if nej is None:
        return None
    a, b, _ = useky[nej[1]]
    # mělký ústupek pod arkýřem bytového domu není závětří: má okna, ne dveře
    return nej[1] if v["sirka"] >= .78 or sirka_vrat(v, float(np.hypot(*(b - a)))) else None


def sirka_vrat(v, L):
    """Mělký široký výklenek u nebytového domu jsou zapuštěná vrata; vrací jejich šířku, jinak 0."""
    return min(L - .3, 5.2) if v["druh"] == "vyklenek" and v["sirka"] < .46 and L > 2.6 and v["plocha"].area / L < 1.5 and v["obrys"].area > 120 else 0


def nacti_vchody():
    if not os.path.exists(WEB + "vchody.json"):
        return None
    with open(WEB + "vchody.json") as f:
        return STRtree(shapely.points([[v[0], v[1]] for v in json.load(f)["v"]]))


def okna(L, V, v, novy, volno):
    """Okna jedné stěny: obchodní přízemí má výklady a prosklené dveře, bytové běžná okna; volno(u, w) = místo bez dveří."""
    ram = 2 if novy else 0
    o = []
    if v["druh"] in ("podloubi", "pruchod") and v["obrys"].area > 160:
        if L < 5 or V < 2.15:
            return []
        n = int((L - .8) // 3.6)
        for i in range(n):
            u, dv = L / n * (i + .5), i % 4 == 1
            w, dole = (1.05, .04) if dv else (2.5, .42 if i % 3 else .12)
            o.append([u - w / 2, u + w / 2, dole, min(2.42, V - .2) - dole, 0, .10, 1 if dv else 2, 0., 1, 2, 0])
    elif v["druh"] == "vyklenek" or v["druh"] == "podloubi":
        if L < 2.1 or V < 2.2:
            return []
        n = max(1, int((L - .7) // 3.3))
        w = 1.5 if L / n > 2.5 else 1.2
        for i in range(n):
            u = L / n * (i + .5)
            o.append([u - w / 2, u + w / 2, .92, min(1.42, V - 1.1), 0, .13, 1 if w < 1.3 else 2, 0., 1, ram, 0])
    return [q for q in o if volno((q[0] + q[1]) / 2, q[1] - q[0])]


def steny_uzlu(OT, T, cell, STENY, vzhled, DRUH, NOVY, BUNKA, domy):
    """vzhled {dům: (barva, styl, barvy novostavby nebo None)}, domy = (klíče, STRtree půdorysů). Vrací {průchod s hotovými stěnami: barva domu sRGB}."""
    ids, P3, t3 = domy
    vch = nacti_vchody()
    hotovo = {}
    for j, v in enumerate(OT.V):
        f, U = useky_sten(v)
        c = [i for i in t3.query(f.buffer(.3), predicate="intersects") if ids[i] in vzhled]
        if not c or not U:
            continue
        hl = ids[max(c, key=lambda i: shapely.intersection(P3[i], f.buffer(.3)).area)]
        yz, ys = v["pata"], v["strop"]
        zad = zadni_stena(v, f, U, vch)
        for i, (a, b, n) in enumerate(U):
            q = (a + b) / 2 - n * .35
            k = next((ids[x] for x in t3.query(shapely.Point(*q), predicate="within") if ids[x] in vzhled), hl)
            barva, styl, S = vzhled[k]
            ex = np.array([n[1], -n[0]])                 # doprava při pohledu zevnitř průchodu
            pa, pb = (a, b) if (b - a) @ ex > 0 else (b, a)
            L, V, u0 = float(np.hypot(*(b - a))), ys - yz, float(pa @ ex)

            def volno(u, w, pa=pa, ex=ex, i=i, L=L, v=v, zad=zad):
                if i == zad and abs(u - L / 2) < w / 2 + max(.75, sirka_vrat(v, L) / 2 + .2):
                    return False
                return vch is None or not len(vch.query(shapely.Point(*(pa + ex * u)), predicate="dwithin", distance=w / 2 + 1.25))
            O_ = okna(L, V, v, S is not None, volno)
            pole = None
            if S is not None:
                pole = np.full((4, max(1, int(np.ceil(L / .3)))), S["zaklad"], int)
                pole[1:] = S["sokl"] if v["druh"] == "podloubi" and S.get("obchod") else S["zaklad"]
                pole[3:] = S["sokl"]
            pid = T.panel(L, V + .8, V, V, 1, NOVY if S is not None else styl, O_, pole, zakl=barva)
            xyz = np.array([[pa[0], ys, pa[1]], [pb[0], ys, pb[1]], [pb[0], yz - .8, pb[1]], [pa[0], yz - .8, pa[1]]])
            r4 = np.array([[0, 0], [L, 0], [L, V + .8], [0, V + .8]])
            m = (a + b) / 2
            cell[int(m[0] // BUNKA), int(m[1] // BUNKA)].pridej(xyz, r4, [n[0], 0, n[1]], DRUH["stena"], pid, [[0, 2, 1], [0, 3, 2]])
            STENY.append((pid, int(k), np.float32(ex), np.float32(n), u0, float(ys), float(pa @ n), np.float32(r4[[[0, 2, 1], [0, 3, 2]]])))
        hotovo[j] = tuple(int(c) for c in np.clip(np.asarray(vzhled[hl][0]) ** (1 / 2.2) * 255, 30, 235))
    return hotovo
