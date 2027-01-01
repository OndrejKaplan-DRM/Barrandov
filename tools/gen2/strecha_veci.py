"""Věci na plochých střechách: větrací jednotky a vzduchotechnika na skutečných místech; výlezy, antény a paraboly podle zvyklostí.

Hlavici prozradí na snímku 5 cm její stín: dva stíny vedle sebe jsou dvojitá hlavice s potrubím, velký stín je vzduchotechnika.
Natočení se srovná s osou domu, barva (pozink × cihlová) se přečte ze snímku. Strojovny výtahů má už 3D model budov.

Vstup: budovy.pkl (střechy z budovy.py). Výstup: web/data/strechy_veci.json {druh: [x, y, z, natočení, …]}.
"""
import json
import sys

import cv2
import numpy as np
import shapely
from shapely import STRtree

import klin
from budovy import W_, zem
from pasy import je_pas
from spolecne import vystup
from znaceni5 import orto5


STIN = np.array([-.15, -.85])                            # kam a jak daleko padá stín na metr výšky (změřeno na strojovnách výtahů)


# vysílače mobilních operátorů na strojovnách výtahů, jak jsou vidět na snímku 5 cm a na uličních fotkách: dům → místa po obvodu strojovny
# (podíl šířky a hloubky od severozápadního rohu; druh 1 = dva panely, 2 = panel a mikrovlnný talíř) a počet skříní na střeše vedle
VYSILACE = {
    170613: ([(0, .05, 1), (0, .55, 1), (1, .12, 1), (1, .80, 1), (.92, 1, 2)], 2),
    171766: ([(0, .45, 1), (0, .70, 1), (0, .95, 2), (1, .35, 1), (1, .60, 1), (1, .05, 2), (.12, 0, 1), (.80, 0, 1), (.12, 1, 1)], 4),
    171296: ([(0, .10, 1), (0, .45, 1), (0, .85, 1), (1, .20, 1), (1, .55, 1), (1, .90, 1), (.45, 0, 2), (.30, 1, 1), (.75, 1, 1)], 4),
    170181: ([(1, .10, 2), (1, .45, 1), (.96, 0, 1)], 2),
    167694: ([(1, .02, 1), (1, .42, 1), (1, .62, 1), (1, .85, 2)], 2),
    167519: ([(1, .12, 2), (1, .38, 1), (.86, .80, 1)], 1),
    169720: ([(0, .10, 1), (0, .35, 1), (1, .15, 1), (.75, 1, 2)], 2),
}


def vysilace(B, O):
    """Stožárky a skříně operátorů na strojovnách z VYSILACE."""
    for b, (M, skrini) in VYSILACE.items():
        q = max(((y, p) for p, y, k, _ in B["strechy"] if k == b and p.area < 70), key=lambda e: e[0], default=None)
        if q is None:
            print("vysílač: dům", b, "nemá strojovnu")
            continue
        y, p = q
        r = np.array(p.minimum_rotated_rectangle.exterior.coords)[:4]
        r = r[np.argsort(r[:, 1])]                        # dva severní rohy, dva jižní; v každé dvojici západní první
        a, c = sorted(r[:2].tolist()), sorted(r[2:].tolist())
        a, ex, ey = np.array(a[0]), np.array(a[1]) - a[0], np.array(c[0]) - a[0]
        st = a + ex / 2 + ey / 2
        for u, v, d in M:
            x, z = a + ex * u + ey * v
            ven = np.array([x, z]) - st
            n = ex * np.sign(u - .5) / np.hypot(*ex) if abs(u - .5) > abs(v - .5) else ey * np.sign(v - .5) / np.hypot(*ey)
            x, z = np.array([x, z]) + n * .12
            O["stozar%d" % d] += [round(float(x), 2), round(float(y), 2), round(float(z), 2), round(float(np.arctan2(-ven[1], ven[0])), 2)]
        dole = min(k_y for g, k_y, k, _ in B["strechy"] if k == b and g.area > 150 and k_y > y - 5)
        for i in range(skrini):
            x, z = a + ex * (.16 + .2 * i) + ey * (1 + 1.1 / np.hypot(*ey))
            O["skrine"] += [round(float(x), 2), round(float(dole), 2), round(float(z), 2), round(float(np.arctan2(-ex[1], ex[0])), 2)]


def hlavice(p, y, vyssi, ex):
    """Větrací hlavice a jednotky podle jejich stínů na snímku 5 cm: [(x, z, úhel, druh)]; druh 1 = jedna hlavice, 2 = dvě spojené potrubím, 3 = velká jednotka.

    Hlavice má kolem metru na výšku a na jih od svého stínu; stíny strojoven a vyšších sousedů se předem vynechají."""
    x0, z0, x1, z1 = p.bounds
    n = int(max(x1 - x0, z1 - z0) * 20) + 2
    if n > 3600 or x1 > 1430:
        return []
    im = orto5(x0, z0, n)
    jas = cv2.GaussianBlur(im, (0, 0), 1.2).mean(2)
    f = lambda c: np.round(((np.asarray(c)[:, :2] - (x0, z0)) * 20 - .5) * 16).astype(np.int32)
    m = np.zeros((n, n), np.uint8)
    vn = p.buffer(-.55)
    for g in shapely.get_parts(vn):
        if g.geom_type == "Polygon" and not g.is_empty:
            cv2.fillPoly(m, [f(c.coords) for c in (g.exterior, *g.interiors)], 1, 8, 4)
    for g, h in vyssi:                                   # vyšší části a jejich stín
        kr = shapely.union_all([shapely.affinity.translate(g, *(STIN * h * k)) for k in np.linspace(0, 1.25, 6)]).buffer(.75)
        for q in shapely.get_parts(kr):
            if q.geom_type == "Polygon":
                cv2.fillPoly(m, [f(q.exterior.coords)], 0, 8, 4)
    if m.sum() < 8000:
        return []
    med = float(np.median(jas[m > 0]))
    if med < 62:                                         # střecha celá ve stínu nebo skoro černá
        return []
    d = ((jas < min(.56 * med, med - 30)) & (m > 0)).astype(np.uint8)
    d = cv2.morphologyEx(d, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    k, L, st, c = cv2.connectedComponentsWithStats(d, connectivity=8)
    B = []
    for i in range(1, k):
        pl = st[i, cv2.CC_STAT_AREA] / 400.
        if .12 < pl < 9:
            jj, ii = np.nonzero(L == i)
            q = np.c_[ii, jj] / 20. + (x0, z0)
            C = np.cov(q.T)
            l, E = np.linalg.eigh(C)
            B.append([q.mean(0) - STIN * .85, pl, 3.4 * np.sqrt(l[1]), E[:, 1], 3.4 * np.sqrt(l[0])])
    osy = (ex, np.array([-ex[1], ex[0]]))
    out, vzato = [], set()
    for i, (s, pl, de, sm, si) in enumerate(B):
        if i in vzato or pl < .30 and all(np.hypot(*(s - o[0])) > 2.4 for j, o in enumerate(B) if j != i):
            continue
        o = max(osy, key=lambda v: abs(v @ sm))
        if pl > 4.5 and si > 1.2:
            out.append((*s, float(np.arctan2(-o[1], o[0])), 3))
            continue
        if si < .42 and de > 1.4:                        # úzký proužek je stín římsy nebo stěny
            continue
        if de > 2.2 and de > 1.8 * si:                   # stín obou hlavic i s potrubím v jednom kuse
            out.append((*s, float(np.arctan2(-o[1], o[0])), 2))
            continue
        par = None
        for j, (t, ql, *_) in enumerate(B):
            if j <= i or j in vzato or ql > 3:
                continue
            v = t - s
            l = np.hypot(*v)
            o2 = max(osy, key=lambda q: abs(q @ v))
            if 1.1 < l < 2.7 and abs(v @ o2) > .90 * l and (par is None or l < par[0]):
                par = (l, j, o2)
        if par:
            vzato.add(par[1])
            q = (s + B[par[1]][0]) / 2
            out.append((*q, float(np.arctan2(-par[2][1], par[2][0])), 2))
        else:
            out.append((*s, float(np.arctan2(-osy[0][1], osy[0][0])), 1))
    return out if len(out) < p.area / 9 else []


def barva(x, z):
    """Cihlově hnědá (1), nebo pozinkovaná (0) hlavice."""
    im = orto5(x - .7, z - .7, 28).reshape(-1, 3).astype(float)
    im = im[im.mean(1) > 60]
    return int(len(im) > 60 and np.percentile(im[:, 2] - im[:, 0], 70) > 26)


def main():
    B = vystup("budovy.pkl")
    S = [(*q, B["sikme"].get(i, ())) for i, q in enumerate(B["strechy"]) if not je_pas(q[2])]      # terasy předsazených průčelí (pasy.py) střechou nejsou
    P = np.array([s[0] for s in S], object)
    Y = np.array([s[1] for s in S])
    t = STRtree(P)
    O = {k: [] for k in ("komin", "vylez", "antena", "parabola", "vzt", "hlavice2", "hlavice1", "hlavice2h", "hlavice1h", "stozar1", "stozar2", "skrine")}
    videno = 0
    vch = {}
    with open(W_ + "vchody.json", encoding="utf-8") as f:
        for v in json.load(f)["v"]:
            if v[5]:                                     # jen vchody s číslem popisným, ne vedlejší dveře
                vch.setdefault(v[8], []).append((v[0], v[1], v[3]))
    for i, (p, y, b, a, roviny) in enumerate(S):
        if p.area < 95:
            continue

        def vys(x, z, y=y, roviny=roviny):
            """Výška střechy v bodě; šikmá střecha se skládá z rovin."""
            return next((float(x * f[0] + z * f[1] + f[2]) for g, f in roviny if g.distance(shapely.Point(x, z)) < .05), float(y))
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
                O[druh] += [round(float(x), 2), round(vys(x, z), 2), round(float(z), 2), round(uhel if uh is None else uh, 2)]
                return True
            return False
        vyssi = [(P[j], min(Y[j] - y, 30.)) for j in t.query(p.buffer(9), predicate="intersects") if Y[j] > y + .5]
        hr = hlavice(p, y, vyssi, u) if p.area > 60 else []
        for x, z, uh, k in hr:
            if vn.contains(shapely.Point(x, z)):
                O[{1: "hlavice1", 2: "hlavice2", 3: "vzt"}[k] + ("h" if k < 3 and barva(x, z) else "")] += [round(float(x), 2), round(vys(x, z), 2), round(float(z), 2), round(uh, 2)]
        videno += bool(hr)
        for vx, vz, va in vch.get(b, ()) if h > 12 else ():         # výlez na střechu je nad schodištěm, pokud tam není strojovna výtahu
            for hl in (4.6, 6., 3.4, 7.6):
                x, z = vx - np.sin(va) * hl, vz - np.cos(va) * hl
                if any(q_.distance(shapely.Point(x, z)) < 3. for q_, _ in vyssi if q_.area < 90):
                    break                                # nad schodištěm stojí strojovna, výlez je v ní
                if volno(x, z, .9):
                    O["vylez"] += [round(float(x), 2), round(vys(x, z), 2), round(float(z), 2), round(float(-np.arctan2(u[1], u[0])), 2)]
                    break
        if h > 7 and a:
            s = -L / 2 + r.uniform(1.8, 3.2)
            k = 0
            while s < L / 2 - 1.5:                       # dvojice odvětrání jader
                if not hr:
                    dej("komin", s, -W * .13 + r.uniform(-.2, .2))
                    dej("komin", s + r.uniform(.8, 1.4), W * .13 + r.uniform(-.2, .2))
                if k % 3 == 1 and not vch.get(b):
                    dej("vylez", s + 2.6, r.uniform(-.08, .08) * W, rr=.9)
                if r.rand() < (.30 if h > 15 else .18):
                    dej("antena", s + 1.9, r.uniform(-.3, .3) * W)
                if r.rand() < .22:
                    dej("parabola", s + 3.1, r.uniform(-.34, .34) * W, float(np.pi * 1.5 + r.uniform(-.35, .35)))
                s += r.uniform(5.4, 7.4)
                k += 1
        if not hr and p.area > 420 and (h < 14 or r.rand() < .3):       # obchody, školy, haly: jednotky vzduchotechniky
            for _ in range(int(min(9, p.area / 260))):
                dej("vzt", r.uniform(-.42, .42) * L, r.uniform(-.38, .38) * W, rr=1.6)
    for k, V in O.items():                               # ve střešní zahradě u rotundy žádné jednotky nejsou
        O[k] = [c for i in range(0, len(V), 4) if not (abs(V[i + 1] - klin.ZAHRADA_Y) < 3 and any(p.buffer(.4).contains(shapely.Point(V[i], V[i + 2])) for p in klin.ZAHRADA)) for c in V[i:i + 4]]
    vysilace(B, O)
    json.dump(O, open(W_ + "strechy_veci.json", "w"), separators=(",", ":"))
    print("střech s hlavicemi podle snímku", videno, {k: len(v) // 4 for k, v in O.items()})


if __name__ == "__main__":
    sys.exit(main())
