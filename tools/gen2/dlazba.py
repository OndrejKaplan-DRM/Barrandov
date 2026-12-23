"""Druh a barva dlažby podle snímku 5 cm: červená, růžová a světlá dlažba proti asfaltu → dlazba.pkl [(materiál, Polygon)].

Technická mapa zná jen „chodník“ a „zpevněná plocha“, OpenStreetMap povrch u většiny chodníků nemá. Barva se čte jen z osvětlených hladkých bodů
(auta, stíny, listí a čáry nic nedokazují), vyhladí se přes 0,8 m a drobné skvrny se zahodí. Kde doklad chybí, platí značka z mapy.
"""
import sys

import cv2
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import Polygon

import znaceni5 as Z5
from spolecne import DATA, OUT, X0, Z0, Z1, uloz, vystup

DRUHY = ("chodnik", "zpevnena", "parkoviste")
DL = ("asfalt", "svetla", "ruzova", "cervena")               # pořadí tříd; 0 v rastru = bez dokladu
K = .2                                                       # m na bod
D = 1024                                                     # bodů na dílek (4096 bodů snímku)


def dilek(i, j):
    """Doklady tříd v jednom dílku snímku: (D, D, 4) nebo None."""
    a = cv2.imread(DATA + "orto5/d_%d_%d.jpg" % (i, j))
    if a is None:
        return None
    f = cv2.resize(a, (D, D), interpolation=cv2.INTER_AREA)
    L = cv2.cvtColor(cv2.medianBlur(f, 3), cv2.COLOR_BGR2LAB).astype(np.float32)
    l, u, v = L[..., 0] / 2.55, L[..., 1] - 128, L[..., 2] - 128
    s = cv2.blur(l, (5, 5))
    hrube = np.sqrt(np.maximum(cv2.blur(l * l, (5, 5)) - s * s, 0))
    ok = (hrube < 5.5) & (l > 42)
    W = np.zeros((D, D, 4), np.float32)
    W[..., 0] = ok & (np.abs(u - .3) < 2.6) & (v < 9.) & (v > -4) & (l < 68)
    W[..., 1] = ok & (np.abs(u) < 3.2) & (v < 13) & (l > 74) & (l < 95)
    W[..., 2] = ok & (u >= 3.8) & (u < 8.5) & (v > 4) & (v < 17) & (l > 50)
    W[..., 3] = ok & (u >= 8.5) & (v > 3) & (v < 24)
    return W


def rastr():
    """Třída dlažby po 20 cm v celé oblasti snímku (0 = bez dokladu)."""
    i0, i1 = int((X0 - Z5.X05) // 204.8), int((1240 - Z5.X05) // 204.8)
    j0, j1 = int((Z0 - Z5.Z05) // 204.8), int((Z1 - Z5.Z05) // 204.8)
    R = np.zeros(((j1 - j0 + 1) * D, (i1 - i0 + 1) * D), np.uint8)
    for j in range(j0, j1 + 1):
        for i in range(i0, i1 + 1):
            W = dilek(i, j)
            if W is None:
                continue
            V = cv2.GaussianBlur(W, (0, 0), .8 / K)
            n = V.sum(-1)
            R[(j - j0) * D:(j - j0 + 1) * D, (i - i0) * D:(i - i0 + 1) * D] = np.where(n > .10, V.argmax(-1) + 1, 0)
    return R, (Z5.X05 + i0 * 204.8, Z5.Z05 + j0 * 204.8)


def bez_aut(R, roh):
    """Střechy zaparkovaných aut a jejich stíny jsou hladké a šedé jako asfalt: pod nimi doklad není."""
    from auta0 import TYP
    A = np.fromfile(OUT + "auta0.bin", TYP)
    x, z, a, q = A["x"] / 10., -A["n"] / 10., A["a"] / 255 * 2 * np.pi, A["l"] / 40. + .25
    u = np.array([[1, 1], [1, -1], [-1, -1], [-1, 1]])
    R = np.array(R)
    for sx, sz in ((0, 0), (-.1, -.6), (-.2, -1.2)):         # stín na snímku padá k severu
        P = np.stack([x[:, None] + np.cos(a)[:, None] * q[:, None] * u[:, 0] + np.sin(a)[:, None] * 1.15 * u[:, 1] + sx,
                      z[:, None] - np.sin(a)[:, None] * q[:, None] * u[:, 0] + np.cos(a)[:, None] * 1.15 * u[:, 1] + sz], -1)
        for p in np.round((P - roh) / K * 16 - 8).astype(np.int32):
            cv2.fillConvexPoly(R, p, 0, 8, 4)
    return R


def plochy(R, roh, p, druh="chodnik"):
    """Rozdělí jednu zpevněnou plochu na kusy dlažby; vrací i jednotný asfalt, místa bez dokladu ne."""
    b = p.bounds
    u0, v0 = max(int((b[0] - roh[0]) / K) - 2, 0), max(int((b[1] - roh[1]) / K) - 2, 0)
    u1, v1 = min(int((b[2] - roh[0]) / K) + 3, R.shape[1]), min(int((b[3] - roh[1]) / K) + 3, R.shape[0])
    if u1 - u0 < 3 or v1 - v0 < 3:
        return []
    r = R[v0:v1, u0:u1]
    m = np.zeros(r.shape, np.uint8)
    s = np.array([roh[0] + u0 * K, roh[1] + v0 * K])
    cv2.fillPoly(m, [np.round((np.asarray(g.coords) - s) / K * 16 - 8).astype(np.int32) for g in (p.exterior, *p.interiors)], 1, 8, 4)
    h = np.bincount(r[m > 0], minlength=5)[1:]
    n = h.sum()
    if n < 12:
        return []
    k = int(h.argmax())
    if druh == "parkoviste":                                 # řada stání je celá z jednoho materiálu; asfalt navyšují neodečtená auta
        c, s_ = (h[2] + h[3]) / n, h[1] / n
        if c > (.25 if s_ < .1 else .42) and c > s_:
            return [("cervena" if h[3] > h[2] else "ruzova", p)]
        if p.area < 900:
            return [("svetla", p)] if s_ > .5 else []
    if h[k] > .70 * n or p.area < 30:                        # jednotná plocha: hranice je hrana z mapy
        return [(DL[k], p)] if k or n > .35 * (m > 0).sum() else []
    # smíšená: neznámé body převezmou nejbližší známou třídu, pak vyhladit a rozdělit
    d, l = cv2.distanceTransformWithLabels((r == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    t = np.zeros(l.max() + 1, np.uint8)
    t[l[r > 0]] = r[r > 0]
    q = t[l]
    o = []
    for c in range(1, 4):
        w = cv2.GaussianBlur((q == c + 1).astype(np.float32), (0, 0), .7 / K) > .5
        K_, H = cv2.findContours(w.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        g = []
        for i, x in enumerate(K_):
            if len(x) < 12 or H[0][i][3] >= 0:
                continue
            g.append(Polygon(x[:, 0] * K + s + K / 2, [K_[y][:, 0] * K + s + K / 2 for y in range(len(K_)) if H[0][y][3] == i and len(K_[y]) > 24]).buffer(0))
        if g:
            z = shapely.intersection(shapely.union_all(g).buffer(.4).buffer(-.8).buffer(.4).simplify(.08), p, grid_size=.005)
            for x in shapely.get_parts(z):
                # druh dlažby se mění napříč cestou nebo u hrany plochy; skvrna uprostřed je stín, oprava nebo špína, ne jiný povrch
                if x.geom_type == "Polygon" and x.area > max(24, .10 * p.area) and shapely.difference(x.boundary, p.boundary.buffer(.35)).length < .25 * x.length:
                    o.append((DL[c], x))
    return o


def main():
    if "-r" in sys.argv:                                     # rastr z minulého běhu (snímek se nemění)
        R, roh = np.load(OUT + "dlazba_rastr.npy", mmap_mode="r"), (Z5.X05 + int((X0 - Z5.X05) // 204.8) * 204.8, Z5.Z05 + int((Z0 - Z5.Z05) // 204.8) * 204.8)
    else:
        R, roh = rastr()
        np.save(OUT + "dlazba_rastr.npy", R)
    R = bez_aut(R, roh)
    S = [s for s in vystup("plochy.pkl") if s[0] in DRUHY and s[2].bounds[0] < 1240 and s[2].area > 2.5]
    out, c = [], {}
    for d, kod, p in S:
        for k, q in plochy(R, roh, p, d):
            out.append((k, q))
            c[d, k] = c.get((d, k), 0) + q.area
    uloz("dlazba.pkl", out)
    print("zpevněných ploch", len(S), "%.1f ha" % (sum(s[2].area for s in S) / 1e4), "dlažba", {"%s/%s" % k: round(v) for k, v in sorted(c.items(), key=lambda q: -q[1])})


def asfaltove():
    """Zpevněné plochy, které jsou na snímku skoro celé šedé jako vozovka: středy, podle kterých je pozná povrchy.py."""
    return {klic(p) for k, p in vystup("dlazba.pkl") if k == "asfalt"}


def klic(p):
    return round(p.centroid.x, 1), round(p.centroid.y, 1), round(p.area)


def pouzij(tri, M):
    """Trojice (druh, materiál, plocha) z povrchy.py: zpevněné plochy dostanou dlažbu ze snímku; mlatové cesty a kostky zůstávají."""
    B = [b for b in vystup("dlazba.pkl") if b[0] != "asfalt"]
    P, C = np.array([p for _, p in B], object), [M[k] for k, _ in B]
    t = STRtree(P)
    o = []
    for d, m, p in tri:
        j = t.query(p, predicate="intersects") if d in DRUHY and m not in (M["mlat"], M["hlina"], M["kostky"], M["pisek"]) else ()
        if len(j):
            for i in j:
                o += [(d, C[i], q) for q in shapely.get_parts(shapely.intersection(p, P[i], grid_size=.002)) if q.geom_type == "Polygon" and q.area > .01]
            p = shapely.difference(p, shapely.union_all(P[j]), grid_size=.002)
        o += [(d, m, q) for q in shapely.get_parts(p) if q.geom_type == "Polygon" and q.area > .01]
    return o


if __name__ == "__main__":
    sys.exit(main())
