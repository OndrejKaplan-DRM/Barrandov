"""Vnitřky bytových domů pro technickou mapu: rámy sekcí se schodištěm u skutečného vchodu, výšky pater, sklepy a garáže → sekce v registru.

Dispozice samotné kreslí aplikace (src/struktura/vnitrek.js) z odhadu v uvnitr.json: počty bytů a pater jsou z RÚIAN, uspořádání je odhad.
"""
import collections
import json
import pickle
import sys

import numpy as np
import shapely
import shapely.ops

from vykres import OUT, WEB, X0, Z0, vystup


def ram(p):
    """Nejmenší obdélník: střed, delší osa, délka, hloubka."""
    c = np.asarray(p.minimum_rotated_rectangle.exterior.coords)[:4]
    a, b = c[1] - c[0], c[2] - c[1]
    la, lb = np.hypot(*a), np.hypot(*b)
    if la < lb:
        a, la, lb = b, lb, la
    return c.mean(0), a / la, la, lb


def dily(p, hl=0):
    """Rozdělí lomený půdorys na skoro obdélníkové části řezem od vnitřního rohu."""
    p = p.simplify(.4)
    ram_ = p.minimum_rotated_rectangle.area
    if p.area / max(ram_, 1) > .8 or hl > 3 or p.area < 160:
        return [p]
    c = np.asarray(shapely.geometry.polygon.orient(p).exterior.coords)[:-1]
    nej = None
    for i in range(len(c)):
        a, b, d = c[i - 1], c[i], c[(i + 1) % len(c)]
        u, v = b - a, d - b
        if u[0] * v[1] - u[1] * v[0] > -1e-6 or min(np.hypot(*u), np.hypot(*v)) < 2.5:
            continue
        for e in (u, v):
            e = e / np.hypot(*e)
            R = [g for g in shapely.ops.split(p, shapely.LineString([b - e * 200, b + e * 200])).geoms if g.area > 1]
            if len(R) < 2 or min(g.area for g in R) < 45:
                continue
            q = sum(g.area ** 2 / g.minimum_rotated_rectangle.area for g in R) / p.area - .03 * len(R)
            if nej is None or q > nej[0]:
                nej = (q, R)
    if nej is None or nej[0] < p.area / ram_ + .04:
        return [p]
    return [d for g in nej[1] for d in dily(g, hl + 1)]


def main():
    D = pickle.load(open(OUT + "vykres_domy.pkl", "rb"))
    U = json.load(open(WEB + "uvnitr.json", encoding="utf-8"))
    V = collections.defaultdict(list)
    for v in json.load(open(WEB + "vchody.json", encoding="utf-8"))["v"]:
        V[v[8]].append(v)
    I = collections.defaultdict(list)
    for i in vystup("budovy.pkl")["info"]:
        I[i["b"]].append(i)
    S, G, st = [], [], collections.Counter()
    for n, d in enumerate(D):
        u = U.get(str(d["id"]), {})
        o, dd = u.get("o", {}), u.get("d", {})
        p = max(getattr(d["g"], "geoms", [d["g"]]), key=lambda a: a.area)
        if p.geom_type != "Polygon" or p.area < 20:
            continue
        c, e, L, H = ram(p)
        steny = [i for i in I.get(d["id"], ()) if i["nk"] > 0 and i["sir"] > 2.5]
        if o.get("garaz"):
            G.append([n, *np.round([c[0], c[1], np.arctan2(e[1], e[0]), L, H], 3).tolist(), int(o["garaz"]), round(d["zem"] - 3.1, 2), int(bool(dd.get("garaz")))])
        if not o.get("byty") or not steny:
            continue
        # patra podle stěny s největší plochou oken
        w = max(steny, key=lambda i: (len(i["okna"]) > 0, i["sir"] * (i["y1"] - i["g"])))
        P, yp, y1 = w["P"], w["yp"], w["y1"]
        nk = max(1, int(round((y1 - yp - d["zem"]) / P + .35)) + 1)
        vch = [np.array(v[:2]) for v in V.get(d["id"], ()) if v[4] != 3]
        for g in dily(p):
            c, e, L, H = ram(g)
            if g.area < 45:
                continue
            v_ = [a for a in vch if g.distance(shapely.Point(a)) < 1.5]
            q = np.array([-e[1], e[0]])
            if v_ and L / H < 1.7:                       # skoro čtvercový dům se vchodem ve štítu: hloubka jde podél delší osy
                m = np.mean(v_, axis=0) - c
                if abs(m @ e) / L > abs(m @ q) / H:
                    e, q, L, H = q, e, H, L
            # strana vchodu; bez vchodu ta, na které je víc schodišťových oken
            if v_:
                s = np.sign(sum((a - c) @ q for a in v_) or 1.)
                st["podle vchodu"] += 1
            else:
                a = [sum(1 for i in steny for k in i["okna"] if k[4] == 3 and np.array(i["n"]) @ (q * z) > .7) for z in (1, -1)]
                s = 1. if a[0] >= a[1] else -1.
                st["podle oken"] += 1
            ey = q * s
            ex = np.array([ey[1], -ey[0]])
            k = max(1, int(round(g.area / max(o["roz"][0] * o["roz"][1], 40.))))
            us = sorted(float((a - c) @ ex) for a in v_ if (a - c) @ ey > H * .1)
            us = [a for i, a in enumerate(us) if not i or a - us[i - 1] > 6]
            if len(us) > 1 and L / len(us) > 9:          # hranice sekcí v půlce mezi vchody
                h = [-L / 2] + [(a + b) / 2 for a, b in zip(us[:-1], us[1:])] + [L / 2]
                st["dělení podle vchodů"] += 1
            else:
                h = np.linspace(-L / 2, L / 2, k + 1).tolist()
            for a, b in zip(h[:-1], h[1:]):
                m = [q_ for q_ in us if a < q_ < b]
                W = b - a
                sx = m[0] - a if len(m) == 1 else W / 2
                z = c + ex * (a + b) / 2
                S.append([n, round(float(z[0]), 2), round(float(z[1]), 2), round(float(np.arctan2(ex[1], ex[0])), 4), round(W, 2), round(H, 2), round(float(sx), 2), round(float(y1 - yp), 2), round(float(P), 3), nk, round(d["zem"], 2),
                          int(bool(dd.get("vytah") or nk > 5)), round(float(g.area / (L * H)), 2)])
    R = json.load(open(WEB + "vykres_registr.bin", encoding="utf-8"))
    R["sekce"], R["garaze"] = S, G
    # půdorys pro podlahy rozloženého domu: rozdíly po decimetru
    R["pudorysy"] = {}
    for n in sorted({s[0] for s in S}):
        p = max(getattr(D[n]["g"], "geoms", [D[n]["g"]]), key=lambda a: a.area).simplify(.12)
        k = np.round((np.asarray(p.exterior.coords)[:-1] - (X0, Z0)) * 10).astype(int)
        R["pudorysy"][n] = np.diff(k, axis=0, prepend=np.zeros((1, 2), int)).ravel().tolist()
    with open(WEB + "vykres_registr.bin", "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, separators=(",", ":"))
    print("sekcí", len(S), "garáží", len(G), dict(st), "medián šířky %.1f hloubky %.1f pater %d" % tuple(np.median(np.array([s[4:6] + [s[9]] for s in S]), 0)))


if __name__ == "__main__":
    sys.exit(main())
