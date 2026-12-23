"""Záhony a trávníky, které jaro neprozradilo: holá hlína v dubnu vypadá jako starý asfalt, v létě je zelená.

Zpevněná plocha pohledu shora, která je na letním snímku 10 cm (2024) zelená, na jarním není šedá a ve fotogrammetrii nad ní není koruna stromu,
je ve skutečnosti záhon, trávník nebo pás keřů. Když zeleň vyplní většinu plochy z technické mapy, změní druh celá plocha (obrys je změřený),
jinak se vyřízne vyhlazený kus. Výstup zelen_leto.pkl [plocha]; pridej(S) ji položí jako trávník.

python3 zelen_leto.py
"""
import os
import sys
from collections import OrderedDict

import cv2
import numpy as np
import shapely
from shapely import STRtree, box

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
from spolecne import DATA, OUT, X0, Z0, uloz, vystup  # noqa: E402

PEVNE = ("vozovka", "parkoviste", "zpevnena", "chodnik")
K, B = .2, 102.4                                         # bod masky a dlaždice výpočtu (m)
NEJMENSI, VYCHOD = 7., 1240.
_dl = OrderedDict()


def orto10(x0, z0, n, t="z"):
    """Výřez snímku 10 cm (BGR, n × n bodů): t = z jaro bez listí, l léto."""
    o = np.zeros((n, n, 3), np.uint8)
    a, b = int(round((x0 + 1843.2) * 10)), int(round((z0 + 1228.8) * 10))
    for j in range(b // 2048, (b + n - 1) // 2048 + 1):
        for i in range(a // 2048, (a + n - 1) // 2048 + 1):
            k = (t, i, j)
            if k not in _dl:
                if len(_dl) > 24:
                    _dl.popitem(last=False)
                q = cv2.imread(DATA + "orto10/%s_%d_%d.jpg" % k)
                _dl[k] = np.zeros((2048, 2048, 3), np.uint8) if q is None else q
            u, v = i * 2048 - a, j * 2048 - b
            x1, y1, x2, y2 = max(0, u), max(0, v), min(n, u + 2048), min(n, v + 2048)
            if x2 > x1 and y2 > y1:
                o[y1:y2, x1:x2] = _dl[k][y1 - v:y2 - v, x1 - u:x2 - u]
    return o


def malba(P, x0, z0, n):
    m = np.zeros((n, n), np.uint8)
    for p in P:
        for g in shapely.get_parts(p):
            if g.geom_type == "Polygon" and not g.is_empty:
                cv2.fillPoly(m, [np.int32((shapely.get_coordinates(r) - [x0, z0]) / K * 16) for r in [g.exterior, *g.interiors]], 1, cv2.LINE_8, 4)
    return m


def maska(x0, z0, n, S, V):
    """Zelené v létě, nešedé na jaře a nízké."""
    q = {t: cv2.resize(orto10(x0, z0, 2 * n, t), (n, n), interpolation=cv2.INTER_AREA).astype(np.float32) for t in "zl"}
    s = {t: a.sum(2) + 1 for t, a in q.items()}
    zel = {t: (2 * a[..., 1] - a[..., 0] - a[..., 2]) / s[t] for t, a in q.items()}
    hneda = (q["z"][..., 2] - q["z"][..., 0]) / s["z"]
    i, j, w = int((x0 + 2160) * 2), int((z0 + 1440) * 2), int(n * K * 2) + 1
    a, b = int(round(x0 - X0)), int(round(z0 - Z0))
    h = cv2.resize(np.asarray(S[j:j + w, i:i + w], np.float32) - 300, (n, n)) - cv2.resize(np.asarray(V[b:b + w // 2 + 1, a:a + w // 2 + 1], np.float32), (n, n))
    jas = s["z"] > 130                                   # v hlubokém stínu barva nic neříká
    modra = (q["l"][..., 0] - q["l"][..., 2]) / s["l"]     # bazén, tyrkysová střecha a zelené auto nejsou zeleň
    return (zel["l"] > .055) & (zel["l"] < .30) & (modra < .06) & (h < 2.2), jas & ((hneda > .035) | (zel["z"] > .035)), jas


def obrys(m, x0, z0):
    """Maska jako mnohoúhelníky po bodech rastru."""
    c, h = cv2.findContours(cv2.copyMakeBorder(m.astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_CONSTANT), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    ven, dira = [], []
    for k, q in zip(c, h[0] if len(c) else ()):
        if len(k) > 3:
            (dira if q[3] >= 0 else ven).append(shapely.Polygon(k[:, 0] * K + [x0 - K / 2, z0 - K / 2]).buffer(K / 2))
    return shapely.difference(shapely.union_all(ven), shapely.union_all([d for d in dira if d.area > 3]))


def vyhlad(p, sigma=.9, krok=.25):
    """Obrys bez zubů kratších než asi 3 m (Gauss podél obvodu)."""
    def prstenec(r):
        n = max(12, int(r.length / krok))
        q = shapely.get_coordinates(shapely.line_interpolate_point(shapely.LineString(r.coords), np.arange(n) * r.length / n))
        w = np.exp(-.5 * (np.minimum(np.arange(n), n - np.arange(n)) * r.length / n / sigma) ** 2)
        return np.fft.ifft(np.fft.fft(q, axis=0) * np.fft.fft(w / w.sum())[:, None], axis=0).real
    return shapely.union_all([shapely.difference(shapely.Polygon(prstenec(g.exterior)).buffer(0), shapely.union_all([shapely.Polygon(prstenec(r)).buffer(0) for r in g.interiors]))
                              for g in shapely.get_parts(p) if g.geom_type == "Polygon" and g.area > 2])


def hladce(p, T, D):
    """Hladký obrys záhonu. Keř, který se v létě jen naklání přes obrubník, není záhon: leží celý v pásu 1,2 m podél kraje zpevněné plochy.
    Úzký proužek dlažby mezi záhonem a krajem plochy patří naopak k záhonu."""
    H = shapely.union_all([D[j] for j in T.query(p.buffer(1.5), predicate="intersects")], grid_size=.01)
    if shapely.intersection(p, H.boundary.buffer(1.2)).area > .62 * p.area:
        return []
    p = vyhlad(p.buffer(.8).buffer(-1.6).buffer(.8))
    p = shapely.union(p, shapely.difference(shapely.intersection(p.buffer(1.), H), H.buffer(-1.)))
    p = shapely.intersection(p.buffer(.5).buffer(-1.1).buffer(.6), H)
    return [g for g in shapely.get_parts(p.simplify(.05)) if g.geom_type == "Polygon" and g.area >= NEJMENSI]


def main():
    from zdroje import Zdroje
    uloz("zelen_leto.pkl", [])
    P = Zdroje().plochy[0]
    J = [i for i, p in enumerate(P) if p[0] in PEVNE and p[2].bounds[0] < VYCHOD]
    T = STRtree(np.array([P[i][2] for i in J], object))
    S, V = np.load(DATA + "mesh_dsm_05.npy", mmap_mode="r"), np.load(OUT + "vyska.npy", mmap_mode="r")
    n = int(B / K)
    e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    podil = np.zeros((len(J), 3))                        # bodů celkem, zelených, z toho i na jaře nešedých
    kusy = []
    for x0 in np.arange(-1843.2, VYCHOD, B):
        for z0 in np.arange(-1228.8, 1228., B):
            j = T.query(box(x0, z0, x0 + B, z0 + B))
            if not len(j):
                continue
            leto, jaro, jas = maska(x0, z0, n, S, V)
            for k in j:
                p = P[J[k]][2]
                if 4 < p.area < 600:
                    m = malba([p.buffer(-.25)], x0, z0, n) > 0
                    podil[k] += m.sum(), (m & leto).sum(), (m & leto & (jaro | ~jas)).sum()
            G = (leto & jaro & (malba([P[J[k]][2] for k in j], x0, z0, n) > 0)).astype(np.uint8)
            G = cv2.morphologyEx(cv2.morphologyEx(G, cv2.MORPH_CLOSE, e), cv2.MORPH_OPEN, e)
            c, L, st, _ = cv2.connectedComponentsWithStats(G)
            for k in range(1, c):
                if st[k][4] * K * K > 1.5:
                    kusy.append(obrys(L == k, x0, z0))
    cele = [P[J[k]][2] for k in np.flatnonzero((podil[:, 0] > 60) & (podil[:, 1] > .62 * podil[:, 0]) & (podil[:, 2] > .55 * podil[:, 0]))]
    U = shapely.union_all(cele).buffer(.05)
    D = np.array([P[i][2] for i in J], object)
    zb = [shapely.difference(g, U) for k in shapely.get_parts(shapely.union_all(kusy)) if k.area > .6 * NEJMENSI for g in hladce(k, T, D)]      # přes hranice dlaždic vcelku
    zb = [g for k in zb for g in shapely.get_parts(k) if g.geom_type == "Polygon" and g.area >= NEJMENSI and g.buffer(-.4).area > .25 * g.area]
    uloz("zelen_leto.pkl", cele + zb)
    print("zeleň podle léta: celých ploch", len(cele), "%.0f m2," % sum(p.area for p in cele), "vyříznutých", len(zb), "%.0f m2" % sum(p.area for p in zb))


def pridej(S):
    from rucne_plochy import poloz
    if not os.path.exists(OUT + "zelen_leto.pkl"):
        return S
    P = vystup("zelen_leto.pkl")
    return poloz(S, "trava", 401, shapely.union_all(P)) if P else S


if __name__ == "__main__":
    sys.exit(main())
