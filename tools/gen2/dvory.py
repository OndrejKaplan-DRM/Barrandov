"""Zaparkované auto je doklad zpevněné plochy: dvory a odstavné plochy, které technická mapa vede jako trávu nebo pole → dvory.pkl, dvory_tesne.pkl.

Auta ze snímku 5 cm (auta0.bin), která by v modelu stála na trávníku, se seskupí a kolem nich se na snímku najde souvislá zpevněná plocha
(šedá, světlá nebo červená, hladká; ne zelená a ne hnědá hlína). Rozestavěná místa se vynechají, tam auta stojí na hlíně.
Plochy přidá uzly/resic.py do pohledu shora jako „zpevnena“ s kódem 796.
"""
import os
import sys

import cv2
import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely import STRtree
from shapely.geometry import Polygon

import znaceni5 as Z5
from spolecne import OUT, X0, Z0, uloz, vystup

MEKKE = ("trava", "pole", "les", "hriste")
KOD = 796
K = .1
AUTO = np.dtype([("x", "<i2"), ("n", "<i2"), ("a", "u1"), ("l", "u1"), ("w", "u1"), ("c", "u1", 3)])


def auta():
    A = np.fromfile(OUT + "auta0.bin", AUTO)
    x, z, a, L, w = A["x"] / 10., -A["n"] / 10., A["a"] / 255 * 2 * np.pi, A["l"] / 20., np.maximum(A["w"] / 20., 1.7)
    e, n = np.c_[np.cos(a), -np.sin(a)], np.c_[np.sin(a), np.cos(a)]
    c = np.c_[x, z]
    r = np.stack([c + e * (s * L / 2)[:, None] + n * (t * w / 2)[:, None] for s, t in ((1, 1), (1, -1), (-1, -1), (-1, 1))], 1)
    return c, r


def zpevneno(x0, z0, n):
    """Mapa zpevněných bodů (1), porostu a hlíny (0) a neznámých (2) v okně n × n m po 10 cm."""
    a = Z5.orto5(x0, z0, int(n * 20))
    if a.mean() < 3:
        return None
    a = cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    L = cv2.cvtColor(cv2.medianBlur(a, 5), cv2.COLOR_BGR2LAB).astype(np.float32)
    l, u, v = L[..., 0] / 2.55, L[..., 1] - 128, L[..., 2] - 128
    s = cv2.blur(l, (7, 7))
    hrube = np.sqrt(np.maximum(cv2.blur(l * l, (7, 7)) - s * s, 0))
    ok = (hrube < 7) & (l > 40)
    zp = ok & ((np.abs(u) < 3) & (v < 10) | (l > 64) & (u < 5) & (v < 14) | (u > 7) & (v < 22) & (l > 46))
    me = (l > 26) & ((u < -2.2) & (v > 7) | (u > 2.2) & (u < 8) & (v > 10.5) & (l < 63) | (u > -2.3) & (v > 11.5) & (l < 60))
    A, B = (cv2.GaussianBlur(q.astype(np.float32), (0, 0), .55 / K) for q in (zp, me & ~zp))
    return np.where(A + B < .08, 2, (A > B).astype(np.uint8)).astype(np.uint8)


def bez_korun(G, auta_):
    """Pod korunou stromu není zem vidět a holé větve jsou šedé jako asfalt: tam platí plocha jen těsně kolem auta (koruny.npy z posledního běhu stromy.py)."""
    if not os.path.exists(OUT + "koruny.npy"):
        return G
    C, k, o = np.load(OUT + "koruny.npy", mmap_mode="r"), .5, []
    el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    for g in G:
        x0, z0, x1, z1 = g.bounds
        i0, j0 = int((z0 - Z0) / k) - 4, int((x0 - X0) / k) - 4
        i1, j1 = int((z1 - Z0) / k) + 5, int((x1 - X0) / k) + 5
        H = np.array(C[max(i0, 0):i1, max(j0, 0):j1], np.float32)
        i0, j0 = max(i0, 0), max(j0, 0)
        kor = cv2.morphologyEx((H > 3).astype(np.uint8), cv2.MORPH_CLOSE, el)
        if kor.mean() < .02:
            o.append(g)
            continue
        h, _ = cv2.findContours(cv2.resize(kor, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        K_ = shapely.union_all([Polygon(c[:, 0] * k / 2 + (X0 + j0 * k + .12, Z0 + i0 * k + .12)).buffer(.3).simplify(.3) for c in h if len(c) > 6])
        z = shapely.union(shapely.difference(g, K_), shapely.intersection(g, auta_)).buffer(-.9).buffer(1.5).buffer(-.6)
        o += [q for q in shapely.get_parts(shapely.intersection(z, g).simplify(.15)) if q.geom_type == "Polygon" and q.area > 9 and q.intersects(auta_)]
    return o


def main():
    S = vystup("plochy0.pkl")
    P = np.array([s[2] for s in S if s[0] in MEKKE], object)
    t = STRtree(P)
    c, r = auta()
    R = shapely.polygons(r)
    m = (c[:, 0] < 1238) & (c[:, 0] > -2030)
    i, j = t.query(shapely.points(c[m]), predicate="within")
    ix = np.unique(np.flatnonzero(m)[i])
    stav = [d["p"].buffer(75) for d in vystup("nove_domy.pkl") if d["druh"] in ("byty", "stavba") and (d.get("rok") or 2025) >= 2024]
    ix = ix[~shapely.contains(shapely.union_all(stav), shapely.points(c[ix]))]
    # souvislé skupiny do 11 m
    par = np.arange(len(ix))

    def koren(q):
        while par[q] != q:
            par[q] = par[par[q]]
            q = par[q]
        return q
    for a, b in cKDTree(c[ix]).query_pairs(11):
        par[koren(a)] = koren(b)
    sk = {}
    for q in range(len(ix)):
        sk.setdefault(koren(q), []).append(ix[q])
    out, bez = [], 0
    for g in sk.values():
        b = shapely.total_bounds(R[g])
        x0, z0 = np.floor(b[0]) - 13, np.floor(b[1]) - 13
        n = int(max(b[2] - x0, b[3] - z0) + 13)
        if n > 150:
            n = 150
        Q = zpevneno(x0, z0, n)
        if Q is None:
            continue
        f = lambda k: np.round((np.asarray(k) - (x0, z0)) / K * 16 - 8).astype(np.int32)
        A = np.zeros(Q.shape, np.uint8)
        for q in g:
            cv2.fillPoly(A, [f(shapely.get_coordinates(R[q].buffer(.45)))], 1, 8, 4)
        dos = cv2.distanceTransform((A == 0).astype(np.uint8), cv2.DIST_L2, 5) * K
        M = ((Q == 1) & (dos < 14) | (A > 0) | (Q == 2) & (dos < 1.6)).astype(np.uint8)
        el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
        M = cv2.morphologyEx(cv2.morphologyEx(M, cv2.MORPH_CLOSE, el(15)), cv2.MORPH_OPEN, el(13)) | A
        _, L = cv2.connectedComponents(M, connectivity=4)
        M = np.isin(L, np.unique(L[(A > 0) & (L > 0)])).astype(np.uint8)
        H, st = cv2.findContours(M, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        o = []
        for k, h in enumerate(H):
            if st[0][k][3] < 0 and len(h) > 10:
                o.append(Polygon(h[:, 0] * K + (x0 + K / 2, z0 + K / 2), [H[y][:, 0] * K + (x0 + K / 2, z0 + K / 2) for y in range(len(H)) if st[0][y][3] == k and cv2.contourArea(H[y]) * K * K > 6]).buffer(0))
        if not o:
            bez += 1
            continue
        z = shapely.union_all(o).buffer(.6, join_style="mitre").buffer(-1.2, join_style="mitre").buffer(.6, join_style="mitre").simplify(.18)
        out += [q for q in shapely.get_parts(z) if q.geom_type == "Polygon" and q.area > 9]
    u = [q for q in shapely.get_parts(shapely.union_all(out)) if q.geom_type == "Polygon"]
    pred = sum(q.area for q in u)
    u = bez_korun(u, shapely.union_all(R[ix]).buffer(2.2))
    print("bez ploch pod korunami stromů %.2f ha z %.2f" % (sum(q.area for q in u) / 1e4, pred / 1e4))
    uloz("dvory.pkl", u)
    uloz("dvory_tesne.pkl", shapely.union_all(R[ix]).buffer(3.5))        # v lese a na hřišti jen bezprostřední okolí aut (holé větve jsou taky šedé)
    print("aut na měkkém povrchu", len(ix), "skupin", len(sk), "ploch", len(u), "%.2f ha" % (sum(q.area for q in u) / 1e4), "bez plochy", bez)


def pridej(S):
    """Vloží nalezené dvory do pohledu shora místo trávy, pole a lesa."""
    P = np.array(vystup("dvory.pkl"), object)
    t, tesne = STRtree(P), vystup("dvory_tesne.pkl")
    o = []
    for d, k, p in S:
        j = t.query(p, predicate="intersects") if d in MEKKE else ()
        if not len(j):
            o.append((d, k, p))
            continue
        u = shapely.union_all(P[j])
        if d in ("les", "hriste"):
            u = shapely.intersection(u, tesne)
        o += [(d, k, q) for q in shapely.get_parts(shapely.difference(p, u, grid_size=.005)) if q.geom_type == "Polygon" and q.area > .05]
        o += [("zpevnena", KOD, q) for q in shapely.get_parts(shapely.intersection(p, u, grid_size=.005)) if q.geom_type == "Polygon" and q.area > .05]
    return o


if __name__ == "__main__":
    sys.exit(main())
