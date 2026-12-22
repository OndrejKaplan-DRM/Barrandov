"""Osy kolejí podle zaměření (technická mapa) a výšky trati; srovnání terénu pod tratí a ostré zdi ve výškovém poli.

Vstup: web/data/tram.json (cesty z grafu OSM), linie 55010; výstup: tram.json s přesnou polohou, vyska.npy.
"""
import json
import shutil
import sys

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d
from shapely import STRtree

from plochy import cary
from spolecne import OUT, X0, X1, Z0, Z1, uloz, vystup

W = "/home/claude/barrandov/web/data/"


def nacti_t():
    import os
    if not os.path.exists(OUT + "tram_v1.json"):
        shutil.copy(W + "tram.json", OUT + "tram_v1.json")
    return json.load(open(OUT + "tram_v1.json"))


def prichyt(x, z, L, t):
    """Posune cestu na zaměřenou osu, kde je do 2 m a stejným směrem; posun vyhladí."""
    P = np.c_[x, z]
    d = np.gradient(P, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    n = np.c_[-d[:, 1], d[:, 0]]
    o = np.full(len(P), np.nan)
    for i, p in enumerate(P):
        a = shapely.LineString([p - n[i] * 2.2, p + n[i] * 2.2])
        best = None
        for j in t.query(a, predicate="intersects"):
            for q in shapely.get_parts(shapely.intersection(L[j], a)):
                if q.geom_type != "Point":
                    continue
                c = np.array(q.coords[0])
                e = shapely.line_locate_point(L[j], q)
                u = np.array(L[j].interpolate(max(0, e - .5)).coords[0])
                v = np.array(L[j].interpolate(e + .5).coords[0])
                s = (v - u) / max(np.linalg.norm(v - u), 1e-9)
                if abs(s @ d[i]) < .97:
                    continue
                r = float((c - p) @ n[i])
                if best is None or abs(r) < abs(best):
                    best = r
        if best is not None:
            o[i] = best
    ok = np.isfinite(o)
    if ok.sum() < 3:
        return P, ok
    f = np.interp(np.arange(len(P)), np.flatnonzero(ok), o[ok])
    # kde osa chybí (tunel, křížení), posun pozvolna doznívá mezi okolními hodnotami
    f = gaussian_filter1d(f, 2.0, mode="nearest")
    return P + n * f[:, None], ok


def main():
    T = nacti_t()
    L, _ = cary({55010: ""})
    L = shapely.get_parts(shapely.line_merge(shapely.union_all(L, grid_size=.01)))
    t = STRtree(L)
    print("os", len(L), round(shapely.length(L).sum()), "m")
    osy = {}
    for k, p in T["paths"].items():
        x, z = np.array(p["x"]), -np.array(p["n"])
        Q, ok = prichyt(x, z, L, t)
        Q[:, 0], Q[:, 1] = gaussian_filter1d(Q[:, 0], 1.2, mode="nearest"), gaussian_filter1d(Q[:, 1], 1.2, mode="nearest")
        d = np.hypot(Q[:, 0] - x, Q[:, 1] - z)
        print(k, len(x), "na ose %.2f" % ok.mean(), "posun medián %.2f 95%% %.2f max %.2f" % (np.median(d), np.percentile(d, 95), d.max()))
        s = np.r_[0, np.cumsum(np.hypot(np.diff(Q[:, 0]), np.diff(Q[:, 1])))]
        s0 = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
        p["x"], p["n"] = Q[:, 0].round(3).tolist(), (-Q[:, 1]).round(3).tolist()
        p["stops"] = [round(float(np.interp(v, s0, s)), 1) for v in p["stops"]]
        osy[k] = dict(P=Q, y=np.array(p["y"]), s=s, t=p["t"], stops=p["stops"], names=p["names"])
    json.dump(T, open(W + "tram.json", "w"), ensure_ascii=False, separators=(",", ":"))
    uloz("osy.pkl", osy)
    vysky(osy)


# povrch trati na cestě A podle staničení (z fotografií): do metru …
TYPY = [(1075, "sterk"), (1405, "travnata_trat"), (1440, "sterk"), (1515, "koleje_panel"), (1615, "koleje_kostky"), (2015, "sterk"), (2035, "koleje_panel"), (2286, "sterk"), (2352, "travnata_trat"), (2420, "koleje_kostky"),
        (2600, "travnata_trat"), (3640, "sterk"), (3705, "koleje_panel"), (4715, "sterk"), (4850, "koleje_kostky"), (9999, "trat_asfalt")]
DELTA = {"sterk": .205, "travnata_trat": .03, "koleje_panel": .006, "koleje_kostky": .006, "trat_asfalt": .004}
PORTALY = [(2145., 2295., -7.4, 4.2), (2521., 2729., -8.5, 3.1)]   # staničení portálů podle technické mapy (76420), stěny vlevo a vpravo od koleje A


def typ_v(s):
    for m, t in TYPY:
        if s < m:
            return t
    return "sterk"


def vzorkuj(H, x, z):
    a = np.clip(np.asarray(x) - X0 - .5, 0, H.shape[1] - 1.001)
    b = np.clip(np.asarray(z) - Z0 - .5, 0, H.shape[0] - 1.001)
    i, j = a.astype(int), b.astype(int)
    f, g = a - i, b - j
    return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g


def vysky(osy):
    """Zdi ve výškovém poli zaostřit, pás trati srovnat na niveletu."""
    from scipy.spatial import cKDTree
    H0 = np.load(OUT + "vyska0.npy").astype(np.float64)
    H = H0.copy()
    # 1) zdi: hodnoty do 2,4 m od zdi převzít z místa 2,7 m daleko na stejné straně
    P, N = [], []
    for k, l in vystup("zdi.pkl"):
        c = shapely.get_coordinates(shapely.segmentize(l, .5))
        d = np.diff(c, axis=0)
        L = np.linalg.norm(d, axis=1)
        m = L > 1e-3
        P.append((c[:-1] + c[1:])[m] / 2)
        N.append(np.c_[-d[m, 1], d[m, 0]] / L[m, None])
    P, N = np.concatenate(P), np.concatenate(N)
    sk = vzorkuj(H0, *(P + N * 2.7).T) - vzorkuj(H0, *(P - N * 2.7).T)
    ok = np.abs(sk) > .7
    P, N = P[ok], N[ok]
    t = cKDTree(P)
    jj, ii = np.unique(np.concatenate([np.stack([np.floor(P[:, 1] - Z0 + a), np.floor(P[:, 0] - X0 + b)], 1) for a in range(-3, 4) for b in range(-3, 4)]).astype(int), axis=0).T
    m = (ii >= 0) & (jj >= 0) & (ii < H.shape[1]) & (jj < H.shape[0])
    ii, jj = ii[m], jj[m]
    q = np.c_[ii + X0 + .5, jj + Z0 + .5]
    d, k = t.query(q, distance_upper_bound=2.4)
    m = np.isfinite(d)
    q, ii, jj, k = q[m], ii[m], jj[m], k[m]
    e = ((q - P[k]) * N[k]).sum(1)
    st = np.where(e >= 0, 1., -1.)
    c = q + N[k] * (st * 2.7 - e)[:, None]
    H[jj, ii] = vzorkuj(H0, c[:, 0], c[:, 1])
    print("zaostřeno zdí", len(P) // 2, "m, bodů", len(ii))
    # 2) trať
    A = osy["A"]
    ta = cKDTree(A["P"])
    Q, Y, D, TT = [], [], [], []
    for k in ("A", "B", "LS", "LB"):
        o = osy[k]
        s = np.arange(0, o["s"][-1], .5)
        p = np.c_[np.interp(s, o["s"], o["P"][:, 0]), np.interp(s, o["s"], o["P"][:, 1])]
        i = np.clip(np.searchsorted(o["s"], s), 0, len(o["s"]) - 1)
        tt = np.array([str(x) for x in o["t"]])[i]
        sa = A["s"][ta.query(p)[1]]
        Q.append(p)
        Y.append(np.interp(s, o["s"], o["y"]))
        D.append(np.array([DELTA[typ_v(v)] if k in "AB" else DELTA["sterk"] for v in sa]))
        TT.append(tt)
    Q, Y, D, TT = map(np.concatenate, (Q, Y, D, TT))
    t = cKDTree(Q)
    S = vystup("plochy.pkl")
    tr = shapely.union_all(np.array([x[2] for x in S if x[0] == "trat"], object))
    shapely.prepare(tr)
    jj, ii = np.unique(np.concatenate([np.stack([np.floor(Q[:, 1] - Z0 + a), np.floor(Q[:, 0] - X0 + b)], 1) for a in range(-6, 7) for b in range(-6, 7)]).astype(int), axis=0).T
    m = (ii >= 0) & (jj >= 0) & (ii < H.shape[1]) & (jj < H.shape[0])
    ii, jj = ii[m], jj[m]
    q = np.c_[ii + X0 + .5, jj + Z0 + .5]
    d, k = t.query(q, k=4)
    w = 1 / (d + .15) ** 2
    y = ((Y + .10 - D)[k] * w).sum(1) / w.sum(1)
    d, k = d[:, 0], k[:, 0]
    je = shapely.contains_xy(tr.buffer(.5), q[:, 0], q[:, 1])
    r = np.where(je, np.clip((5.5 - d) / 1.2, 0, 1), np.clip((3.4 - d) / 1.7, 0, 1))
    r = r * r * (3 - 2 * r)
    r[TT[k] != "."] = 0
    H[jj, ii] = H[jj, ii] * (1 - r) + y * r
    # 3) portály: nad tunelem terén bez propadu, před ním zářez až ke stěně na úrovni trati
    s = np.arange(0, A["s"][-1], .5)
    p = np.c_[np.interp(s, A["s"], A["P"][:, 0]), np.interp(s, A["s"], A["P"][:, 1])]
    tg = np.gradient(p, axis=0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    n = np.c_[-tg[:, 1], tg[:, 0]]
    tp = cKDTree(p)
    for s0, s1, el, ep in PORTALY:
        m = (s > s0 - 20) & (s < s1 + 20)
        x0, z0 = (p[m].min(0) - 14 - (X0, Z0)).astype(int)
        x1, z1 = (p[m].max(0) + 14 - (X0, Z0)).astype(int)
        jj, ii = np.mgrid[z0:z1, x0:x1].reshape(2, -1)
        q = np.c_[ii + X0 + .5, jj + Z0 + .5]
        k = tp.query(q)[1]
        e, sq = ((q - p[k]) * n[k]).sum(1), s[k]
        uv = (sq >= s0) & (sq <= s1) & (e > el - 1.5) & (e < ep + 1.5)
        k2 = np.searchsorted(s, np.clip(sq, s0 + 9, s1 - 9))
        c = p[k2] + n[k2] * e[:, None]
        H[jj[uv], ii[uv]] = vzorkuj(H0, c[uv, 0], c[uv, 1])
        pr = ((sq < s0) & (sq > s0 - 13) | (sq > s1) & (sq < s1 + 13)) & (e > el) & (e < ep)
        H[jj[pr], ii[pr]] = (np.interp(sq, A["s"], A["y"]) + .10 - DELTA["sterk"])[pr]
    np.save(OUT + "vyska.npy", H.astype(np.float32))
    print("trať srovnána, bodů", int((r > .01).sum()))


if __name__ == "__main__":
    sys.exit(main())
