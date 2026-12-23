"""Lesní zem tam, kde mapa vede trávník nebo pole, ale na jarním snímku je pod souvislými korunami hnědé listí.

Technická mapa má v údolích jako „trávu“ i desítky hektarů náletu a sadů, které mezitím zarostly. Rozhodují dvě věci zároveň: podíl korun
v okolí (koruny.npy z posledního běhu stromy.py) a odstín země na bezlistém snímku (a* v Lab; trávník je zelený i v březnu).
"""
import os

import cv2
import numpy as np
import shapely
from shapely.geometry import Polygon

from spolecne import DATA, OUT, X0, Z0

R = 2.                                                   # krok rastru v metrech
KORUN, ZELEN, NEJMIN = .55, -1.2, 400                    # podíl korun, a* země, nejmenší plocha m2


def zelen(tvar):
    """Odstín a* jarního snímku po dvou metrech (kde snímek není, nula)."""
    G = np.zeros(tvar, np.float32)
    for a in range(21):
        for b in range(12):
            im = cv2.imread(DATA + "orto10/z_%d_%d.jpg" % (a, b))
            if im is None:
                continue
            u = cv2.cvtColor(cv2.GaussianBlur(cv2.resize(im, (512, 512), interpolation=cv2.INTER_AREA), (0, 0), 2.), cv2.COLOR_BGR2LAB)[..., 1].astype(np.float32) - 128
            i0, j0 = (204.8 * a - 1843.2 - X0) / R, (204.8 * b - 1228.8 - Z0) / R
            i, j = np.arange(max(0, int(np.ceil(i0))), min(tvar[1], int(i0 + 102.4))), np.arange(max(0, int(np.ceil(j0))), min(tvar[0], int(j0 + 102.4)))
            if len(i) and len(j):
                G[np.ix_(j, i)] = u[np.ix_(np.clip(((j - j0) * 5).astype(int), 0, 511), np.clip(((i - i0) * 5).astype(int), 0, 511))]
    return G


def najdi():
    """Souvislé porosty s hnědou zemí jako polygony."""
    if not os.path.exists(OUT + "koruny.npy"):
        return []
    C = np.load(OUT + "koruny.npy").astype(np.float32)
    k = cv2.resize((C > 3.).astype(np.float32), (C.shape[1] // 4, C.shape[0] // 4), interpolation=cv2.INTER_AREA)
    M = ((cv2.blur(k, (7, 7)) > KORUN) & (cv2.blur(zelen(k.shape), (5, 5)) > ZELEN)).astype(np.uint8)
    E = cv2.getStructuringElement
    M = cv2.morphologyEx(cv2.morphologyEx(M, cv2.MORPH_CLOSE, E(cv2.MORPH_ELLIPSE, (7, 7))), cv2.MORPH_OPEN, E(cv2.MORPH_ELLIPSE, (5, 5)))
    # hladký obrys: rozmazaná maska po metru; řetěz obalů velkého mnohoúhelníku se v GEOS zasekl
    M = (cv2.GaussianBlur(cv2.resize(M.astype(np.float32), None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR), (0, 0), 2.6) > .5).astype(np.uint8)
    K, h = cv2.findContours(M, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    f = lambda c: c[:, 0] * R / 2 + (X0 + R / 4, Z0 + R / 4)
    o = []
    for i, c in enumerate(K):
        if h[0, i, 3] >= 0 or len(c) < 4:
            continue
        d, j = [], h[0, i, 2]
        while j >= 0:
            if len(K[j]) > 3:
                d.append(f(K[j]))
            j = h[0, j, 0]
        p = shapely.make_valid(Polygon(f(c), d).simplify(.8))
        o += [q for q in shapely.get_parts(p) if q.geom_type == "Polygon" and q.area > NEJMIN]
    return o


def pouzij(P, M):
    """[(materiál, polygon)] povrchu: trávník, louka a pole pod lesem dostanou lesní zem."""
    L = np.array(najdi(), object)
    if not len(L):
        return P
    t, o, ha = shapely.STRtree(L), [], 0.
    shapely.prepare(L)
    mekke = {M["trava"], M["louka"], M["pole"]}
    for m, p in P:
        j = t.query(p) if m in mekke else ()
        j = [i for i in j if shapely.intersects(L[i], p)]
        if not j:
            o.append((m, p))
            continue
        if any(shapely.contains_properly(L[i], p) for i in j):
            o.append((M["les"], p))
            ha += p.area / 1e4
            continue
        b = p.bounds                                     # porosty mají tisíce vrcholů: stačí kus kolem plochy
        g = shapely.union_all([shapely.clip_by_rect(L[i], b[0] - 1, b[1] - 1, b[2] + 1, b[3] + 1) for i in j], grid_size=.005)
        a = [q for q in shapely.get_parts(shapely.intersection(p, g, grid_size=.005)) if q.geom_type == "Polygon" and q.area > 12]
        zb = shapely.difference(p, shapely.union_all(a), grid_size=.005) if a else p
        ha += sum(q.area for q in a) / 1e4
        o += [(M["les"], q) for q in a] + [(m, q) for q in shapely.get_parts(zb) if q.geom_type == "Polygon" and q.area > .02]
    print("lesní zem místo trávníku a pole %.1f ha" % ha)
    return o
