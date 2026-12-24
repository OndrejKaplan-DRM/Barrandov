"""Osy kolejí podle zaměření (technická mapa) a výšky trati; srovnání terénu pod tratí a ostré zdi ve výškovém poli.

Vstup: web/data/tram.json (cesty z grafu OSM), linie 55010; výstup: tram.json s přesnou polohou, vyska.npy.
"""
import json
import os
import shutil
import sys

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d
from shapely import STRtree

import smycky
from plochy import cary
from spolecne import DATA, OUT, X0, Z0, uloz, vystup

W = "/home/claude/barrandov/web/data/"


def nacti_t():
    if not os.path.exists(OUT + "tram_v1.json"):
        shutil.copy(W + "tram.json", OUT + "tram_v1.json")
    return json.load(open(OUT + "tram_v1.json"))


def prichyt(x, z, L, t, dosah=5.5):
    """Posune cestu na zaměřenou osu její vlastní koleje.

    Nejbližší osa nestačí: v tunelu je cesta z mapy o 2–3 m vedle, takže se koleje prohodily nebo spojily do jedné. Z os do 5,5 m se proto
    vybírá souvislá posloupnost (dynamické programování): změna osy uprostřed cesty je dražší než větší, ale stálý posun."""
    P = np.c_[x, z]
    d = np.gradient(P, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    n = np.c_[-d[:, 1], d[:, 0]]
    K = []
    for i, p in enumerate(P):
        a = shapely.LineString([p - n[i] * dosah, p + n[i] * dosah])
        r = []
        for j in t.query(a, predicate="intersects"):
            for q in shapely.get_parts(shapely.intersection(L[j], a)):
                if q.geom_type != "Point":
                    continue
                c = np.array(q.coords[0])
                e = shapely.line_locate_point(L[j], q)
                u = np.array(L[j].interpolate(max(0, e - .5)).coords[0])
                v = np.array(L[j].interpolate(e + .5).coords[0])
                s = (v - u) / max(np.linalg.norm(v - u), 1e-9)
                if abs(s @ d[i]) > .955:
                    r.append(float((c - p) @ n[i]))
        if r:
            K.append((i, np.array(sorted(r))))
    if len(K) < 3:
        return P, np.zeros(len(P), bool)
    C, Zp = [.10 * np.abs(K[0][1])], []
    for (i, a), (j, b) in zip(K[:-1], K[1:]):
        m = C[-1][:, None] + 6 * np.maximum(0, np.abs(b[None] - a[:, None]) - .06 * (j - i))
        Zp.append(np.argmin(m, 0))
        C.append(m.min(0) + .10 * np.abs(b))
    q = int(np.argmin(C[-1]))
    vol = [q]
    for z_ in Zp[::-1]:
        q = int(z_[q])
        vol.append(q)
    vol = vol[::-1]
    ii = np.array([k[0] for k in K])
    rr = np.array([k[1][v] for k, v in zip(K, vol)])
    ok = np.zeros(len(P), bool)
    ok[ii] = True
    # kde osa chybí (křížení), posun pozvolna přechází mezi okolními hodnotami
    f = gaussian_filter1d(np.interp(np.arange(len(P)), ii, rr), 2.0, mode="nearest")
    return P + n * f[:, None], ok


def main():
    T = nacti_t()
    L, _ = cary({55010: ""})
    L = shapely.get_parts(shapely.line_merge(shapely.union_all(L, grid_size=.01)))
    t = STRtree(L)
    print("os", len(L), round(shapely.length(L).sum()), "m")
    smycky.doplnit(T, list(L))
    osy = {}
    for k, p in T["paths"].items():
        x, z = np.array(p["x"]), -np.array(p["n"])
        Q, ok = prichyt(x, z, L, t)
        Q[:, 0], Q[:, 1] = gaussian_filter1d(Q[:, 0], 1.2, mode="nearest"), gaussian_filter1d(Q[:, 1], 1.2, mode="nearest")
        if k in smycky.DALSI:                                # odstavné koleje smyček už na zaměřených osách leží
            Q, ok = np.c_[x, z], np.ones(len(x), bool)
        d = np.hypot(Q[:, 0] - x, Q[:, 1] - z)
        print(k, len(x), "na ose %.2f" % ok.mean(), "posun medián %.2f 95%% %.2f max %.2f" % (np.median(d), np.percentile(d, 95), d.max()))
        s = np.r_[0, np.cumsum(np.hypot(np.diff(Q[:, 0]), np.diff(Q[:, 1])))]
        s0 = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
        p["x"], p["n"] = Q[:, 0].round(3).tolist(), (-Q[:, 1]).round(3).tolist()
        p["stops"] = [round(float(np.interp(v, s0, s)), 1) for v in p["stops"]]
        osy[k] = dict(P=Q, y=np.array(p["y"]), s=s, t=p["t"], stops=p["stops"], names=p["names"])
    na_teren(osy)
    profil(osy)
    for k in osy:
        T["paths"][k]["y"] = osy[k]["y"].round(3).tolist()
    for p in (T["paths"]["A"], osy["A"]):                 # odjezd ze Slivence: čelo u označníku je ještě ve smyčce, 9,5 m před začátkem osy A
        p["stops"][0] = ODJEZD_SLIVENEC
    json.dump(T, open(W + "tram.json", "w"), ensure_ascii=False, separators=(",", ":"))
    uloz("osy.pkl", osy)
    import svrsek
    svrsek.main()                                        # povrch trati ze snímku podle nových os
    _SVRSEK.clear()
    vysky(osy)


ODJEZD_SLIVENEC = -9.5


# niveleta kolem tunelů (staničení A, výška): změřeno z výškového modelu v otevřených úsecích, v tunelech plynulý spád
NIVELETA = [(2020, 15.78), (2040, 15.72), (2060, 15.46), (2080, 15.02), (2100, 14.32), (2120, 13.40), (2137, 12.62), (2303, 8.46), (2320, 8.46), (2340, 8.56), (2360, 8.60), (2380, 8.42),
            (2400, 8.09), (2420, 7.56), (2440, 6.93), (2460, 6.24), (2480, 5.42), (2500, 4.76), (2515, 4.30), (2738, .84), (2760, .52), (2780, .36), (2800, .28), (2820, -.12)]


def na_teren(osy):
    """Nová trať stojí na dnešním terénu: kde se niveleta ze staršího modelu liší, převzít ho (smyčka Slivenec jezdila 4,6 m nad zemí)."""
    N, D = np.load(OUT + "dmr_dnes.npy", mmap_mode="r"), np.load(DATA + "vysky_dmr_1m.npy", mmap_mode="r")
    for k, o in osy.items():
        P, y, s = o["P"], np.asarray(o["y"], float), o["s"]
        i, j = np.clip((P[:, 0] + 2304).astype(int), 0, N.shape[1] - 1), np.clip((P[:, 1] + 1792).astype(int), 0, N.shape[0] - 1)
        u = np.arange(0, s[-1] + 1)
        v = gaussian_filter1d(np.interp(u, s, np.asarray(N[j, i], float) - 300), 6, mode="nearest")
        t = np.array([c != "." for c in o["t"]])[np.minimum(np.searchsorted(s, u), len(s) - 1)]
        if k in "ABCD":                                  # u mostů, tunelů a zářezů platí niveleta stavby
            a = np.interp(u, s, osy["A"]["s"][np.hypot(*(osy["A"]["P"][:, None] - P[None]).transpose(2, 0, 1)).argmin(0)]) if len(P) < 4000 else u
            t |= (a > NIVELETA[0][0] - 30) & (a < NIVELETA[-1][0] + 30)
        daleko = gaussian_filter1d(t.astype(float), 12, mode="nearest") < .02
        d = v - np.interp(u, s, y)
        zm = np.abs(gaussian_filter1d(np.interp(u, s, np.asarray(N[j, i], float) - np.asarray(D[j, i], float)), 6, mode="nearest")) > .4     # jen kde se terén změnil
        w = gaussian_filter1d(((np.abs(d) > .5) & daleko & zm).astype(float), 5, mode="nearest")
        w = np.clip(w * 2, 0, 1) if k in "ABCD" else np.ones(len(u))
        o["y"] = np.interp(s, u, np.interp(u, s, y) + d * w)
        if (np.abs(d * w) > .5).any():
            print("niveleta", k, "podle dnešního terénu na", int((np.abs(d * w) > .5).sum()), "m, nejvíc %.1f m" % np.abs(d * w).max())
    for k, (a, b) in {**smycky.SMYCKY, **smycky.DALSI}.items():          # smyčka navazuje na příjezd a odjezd
        if k in osy:
            o, q = osy[k], np.linspace(0, 1, len(osy[k]["y"]))
            u, v = osy[a]["y"][-1] - o["y"][0], osy[b]["y"][0] - o["y"][-1]
            o["y"] = o["y"] + u * np.clip(1 - o["s"] / 40, 0, 1) + v * np.clip(1 - (o["s"][-1] - o["s"]) / 40, 0, 1)


def bez_zlomu(y, s, mez=.020):
    """Výškový oblouk místo zlomu: kde se sklon změní na 10 m víc než o mez, niveletu místně vyhladit (tramvaj by poskočila)."""
    u = np.arange(0, s[-1], 1.)
    v = np.interp(u, s, y)
    for _ in range(400):
        g = np.gradient(v)
        dg = np.zeros(len(v))
        dg[5:-5] = np.abs(g[10:] - g[:-10])
        w = np.clip(gaussian_filter1d((dg > mez).astype(float), 5) * 3, 0, 1)
        if not (dg > mez).any():
            break
        v = v * (1 - w) + gaussian_filter1d(v, 4, mode="nearest") * w
    return np.interp(s, u, v)


def profil(osy):
    """V zářezech a tunelech vede obě koleje stejná plynulá niveleta; jinde bez výškových zlomů a souběžné koleje ve stejné výšce."""
    from scipy.interpolate import PchipInterpolator
    from scipy.spatial import cKDTree
    A, B = osy["A"], osy["B"]
    x, v = np.array(NIVELETA, float).T
    g = np.arange(x[0], x[-1] + 1)
    f = gaussian_filter1d(PchipInterpolator(x, v)(g), 7, mode="nearest")
    w = np.clip(np.minimum(A["s"] - x[0], x[-1] - A["s"]) / 25, 0, 1)
    A["y"] = A["y"] * (1 - w) + np.interp(A["s"], g, f) * w
    k = cKDTree(A["P"]).query(B["P"])[1]
    w = np.clip(np.minimum(A["s"][k] - x[0], x[-1] - A["s"][k]) / 25, 0, 1)
    B["y"] = B["y"] * (1 - w) + gaussian_filter1d(A["y"][k], 2, mode="nearest") * w
    y0 = A["y"].copy()
    A["y"] = bez_zlomu(A["y"], A["s"])
    r = np.hypot(*(A["P"][k] - B["P"]).T)
    w = np.clip((5.2 - r) / 1.2, 0, 1)
    B["y"] = bez_zlomu(B["y"] * (1 - w) + gaussian_filter1d(A["y"][k], 2, mode="nearest") * w, B["s"])
    print("niveleta bez zlomů: největší posun %.2f m" % np.abs(A["y"] - y0).max())


# povrch trati na cestě A podle staničení (z fotografií): do metru …
TYPY = [(1075, "sterk"), (1405, "travnata_trat"), (1440, "sterk"), (1515, "koleje_panel"), (1615, "koleje_kostky"), (2015, "sterk"), (2035, "koleje_panel"), (2286, "sterk"), (2352, "travnata_trat"), (2420, "koleje_kostky"),
        (2600, "travnata_trat"), (3640, "sterk"), (3705, "koleje_panel"), (4715, "sterk"), (4850, "koleje_kostky"), (9999, "trat_asfalt")]
DELTA = {"sterk": .205, "travnata_trat": .03, "koleje_panel": .006, "koleje_kostky": .006, "trat_asfalt": .004}
PORTALY = [(2145.1, 2293.9, -7.4, 4.2), (2520.1, 2726.3, -8.5, 3.1)]   # staničení portálů podle technické mapy (76420), stěny vlevo a vpravo od koleje A


def typ_tabulka(s):
    for m, t in TYPY:
        if s < m:
            return t
    return "sterk"


_SVRSEK = {}


def typ_v(s, k="A"):
    """Povrch trati na staničení s koleje k: podle snímku (svrsek.py), jinak podle tabulky."""
    if not _SVRSEK:
        _SVRSEK.update(vystup("svrsek.pkl") if os.path.exists(OUT + "svrsek.pkl") else {"": None})
    if k in _SVRSEK:
        u, d = _SVRSEK[k]
        return str(d[int(np.clip(round(float(s) * 2), 0, len(d) - 1))])
    return typ_tabulka(s) if k in "AB" else "sterk"


def vzorkuj(H, x, z):
    a = np.clip(np.asarray(x) - X0 - .5, 0, H.shape[1] - 1.001)
    b = np.clip(np.asarray(z) - Z0 - .5, 0, H.shape[0] - 1.001)
    i, j = a.astype(int), b.astype(int)
    f, g = a - i, b - j
    return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g


def tvary():
    """Tvary zastávek a zářezů; výšky okolí z neupraveného výškopisu, aby výsledek nezávisel na předchozím běhu."""
    if not _TVARY:
        from stanice_tvary import Tvary
        from stavby_zaklad import Trat
        H = np.load(OUT + "dmr_dnes.npy", mmap_mode="r")

        def vyska(x, z):
            a, b = np.clip(np.asarray(x, float) + 2304 - .5, 0, H.shape[1] - 1.001), np.clip(np.asarray(z, float) + 1792 - .5, 0, H.shape[0] - 1.001)
            i, j = a.astype(int), b.astype(int)
            u, v = a - i, b - j
            return ((H[j, i] * (1 - u) + H[j, i + 1] * u) * (1 - v) + (H[j + 1, i] * (1 - u) + H[j + 1, i + 1] * u) * v) - 300.
        _TVARY.append(Tvary(Trat(), vyska))
    return _TVARY[0]


_TVARY = []


def portaly():
    """Čáry ústí tunelů: oblouk horní hrany obkladu, pod kterým vede trať."""
    from stanice_tvary import ZAREZY
    return [tvary().usti(jm) for jm in ZAREZY]


def dno(s):
    """Povrch trati proti niveletě (temeno kolejnice je 10 cm nad ní)."""
    return np.array([.10 - DELTA[typ_v(v)] for v in np.atleast_1d(s)])


def zarezy():
    """[(polygon, body, výšky, nad)]: zářezy před portály (nad = False, terén nejvýš u kolejí) a stropy tunelů (nad = True, terén aspoň nad stropem)."""
    from stanice_tvary import ZAREZY
    V, O = tvary(), []
    T = V.T
    y = T.y - .10 + dno(T.s)

    def pas(a, b, e):
        s = np.arange(a, b, 1.)
        return shapely.Polygon(V.xz(np.r_[np.c_[s, V.eb(s) / 2 + e], np.c_[s, V.eb(s) / 2 - e][::-1]]))
    U = {jm: V.vnitrek(jm) for jm in ZAREZY}
    for jm, z in ZAREZY.items():
        g = shapely.intersection(U[jm], pas(z["portal"] - 24, z["portal"] + 24, 8.))
        O.append((max(shapely.get_parts(g), key=lambda q: q.area), T.P, y, False))
    for s0, s1, *_ in PORTALY:
        g = shapely.difference(pas(s0 - 16, s1 + 16, 6.3), shapely.union_all(list(U.values())))
        c = shapely.Point(V.xz([((s0 + s1) / 2, -2.)])[0])
        O.append(([q for q in shapely.get_parts(g) if q.contains(c)][0], T.P, y, True))
    return O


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
    for k in smycky.KOLEJE:
        o = osy[k]
        s = np.arange(0, o["s"][-1], .5)
        p = np.c_[np.interp(s, o["s"], o["P"][:, 0]), np.interp(s, o["s"], o["P"][:, 1])]
        i = np.clip(np.searchsorted(o["s"], s), 0, len(o["s"]) - 1)
        tt = np.array([str(x) for x in o["t"]])[i]
        sa = A["s"][ta.query(p)[1]]
        Q.append(p)
        Y.append(np.interp(s, o["s"], o["y"]))
        D.append(np.array([DELTA[typ_v(v, k)] for v in s]))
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
        H[jj[pr], ii[pr]] = np.interp(sq[pr], A["s"], A["y"]) + dno(sq[pr])
    np.save(OUT + "vyska1.npy", H.astype(np.float32))      # dál tools/uzly/teren.py → vyska.npy
    print("trať srovnána, bodů", int((r > .01).sum()))


if __name__ == "__main__":
    sys.exit(main())
