"""Úzké pruhy, které metrový výškopis neumí: tělesa opěrných zdí (kód 602) a chodníky sevřené mezi zdmi.

Zeď nakreslená v technické mapě jako plocha 0,4–2,5 m široká má korunu v jedné rovině s vyšší stranou; rampa mezi dvěma zdmi má plynulý podélný profil
a napříč je vodorovná; plocha kolem schodů pod střechou má sklon schodů. Z výškopisu s krokem 1 m na nich vycházely hroty a vlny.
Pustit po teren.py. Výstup uzly/uzke.pkl: záplaty výšek pro tin.py a stavby_zaklad.zem (druh „body“: výška podle blízkých vzorků).
"""
import collections
import os
import sys

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely import STRtree

from zdroje import OUT, X0, Z0, vystup  # noqa: I001 (zdroje přidá cestu ke gen2)
from spolecne import uloz  # noqa: E402

NEJ_ZED, NEJ_RAMPA = 2.6, 3.2                            # největší šířka zdi a sevřeného chodníku


def sirka(p):
    return 2 * p.area / max(p.length, 1e-6)


def obvod(p, krok=.8):
    """Body po obvodu a vnější normály."""
    B, N = [], []
    for r in (p.exterior, *p.interiors):
        c = shapely.get_coordinates(shapely.segmentize(r, krok))
        d = np.diff(c, axis=0)
        l = np.hypot(*d.T)
        m = l > .05
        b, n = ((c[:-1] + c[1:]) / 2)[m], np.c_[d[m, 1], -d[m, 0]] / l[m, None]
        n *= np.where(shapely.contains_xy(p, *(b + n * .02).T), -1, 1)[:, None]
        B.append(b)
        N.append(n)
    return np.concatenate(B), np.concatenate(N)


def vzorky(z, x, zz):
    """Výška z nejbližších vzorků (váha klesá se čtvercem vzdálenosti)."""
    d, k = z["strom"].query(np.c_[np.ravel(x), np.ravel(zz)], k=min(4, len(z["y"])))
    d, k = d.reshape(len(d), -1), k.reshape(len(k), -1)
    w = 1 / (d * d + .01)
    return ((z["y"][k] * w).sum(1) / w.sum(1)).reshape(np.shape(x))


def zaplata(g, B, y, **o):
    return dict(g=g, druh="body", y=np.asarray(y, float), strom=cKDTree(B), **o)


def zdi(P, vyska, vyhnout):
    """Tělesa zdí: koruna = vyšší strana, vyhlazená podél zdi. P = polygony kódu 602 bez domu."""
    t = STRtree(vyhnout)
    out = []
    for p in P:
        w = sirka(p)
        if w > NEJ_ZED / 1.15 or p.area < 1.2 or p.length < 5 or len(t.query(p, predicate="intersects")):
            continue
        B, N = obvod(p)
        h = vyska(*(B + N * 1.2).T)
        T = cKDTree(B)
        blizko = T.query_ball_point(B, w + 1.6)
        nej = np.array([np.sort(h[i])[-max(1, len(i) // 5):].mean() for i in blizko])
        nin = np.array([np.sort(h[i])[:max(1, len(i) // 5)].mean() for i in blizko])
        if np.median(nej - nin) < .5:                    # volně stojící zídka: tu staví stavby.py
            continue
        k = T.query_ball_point(B, float(np.clip(p.length / 12, 4.5, 11)))
        out.append(zaplata(p, B, [np.median(nej[i]) * .5 + nej[i].mean() * .5 + .06 for i in k], id="zed"))
    return out


def osa(p, krok=.6):
    """Osa úzkého pruhu: nejdelší cesta po střední čáře (Voronoi z bodů obvodu)."""
    b = shapely.get_coordinates(shapely.segmentize(p.exterior, krok))
    E = shapely.get_parts(shapely.voronoi_polygons(shapely.multipoints(b), only_edges=True))
    c = np.concatenate([np.stack([q[:-1], q[1:]], 1) for q in (shapely.get_coordinates(e) for e in E)])
    shapely.prepare(p)
    c = c[shapely.contains_xy(p, *c[:, 0].T) & shapely.contains_xy(p, *c[:, 1].T)]
    if len(c) < 3:
        return None
    G = collections.defaultdict(list)
    kl = lambda q: (round(float(q[0]), 3), round(float(q[1]), 3))
    for a, d in c:
        a, d = kl(a), kl(d)
        l = float(np.hypot(a[0] - d[0], a[1] - d[1]))
        G[a].append((d, l))
        G[d].append((a, l))

    def nejdal(z):
        D, od, fr = {z: 0.}, {z: None}, [z]
        while fr:
            u = fr.pop()
            for w, l in G[u]:
                if w not in D:
                    D[w], od[w] = D[u] + l, u
                    fr.append(w)
        k = max(D, key=D.get)
        cesta = [k]
        while od[cesta[-1]] is not None:
            cesta.append(od[cesta[-1]])
        return D[k], k, cesta, D
    hotovo, nej = set(), (0., None)
    for z in list(G):                                    # úlomky u rohů jsou samostatné kousky: platí nejdelší cesta ze všech
        if z not in hotovo:
            _, a, _, D = nejdal(z)
            hotovo |= D.keys()
            l, _, cesta, _ = nejdal(a)
            nej = max(nej, (l, cesta), key=lambda q: q[0])
    return shapely.LineString(nej[1]) if nej[1] and len(nej[1]) > 2 else None


def rampy(P, vyska, steny, vyhnout):
    """Chodníky sevřené mezi zdmi: podélný profil vyhlazený na 12 m, napříč rovina. Pruh patří k té úrovni, které je střed blíž; ke druhé ho
    rozmazaný výškopis zvedá nebo shazuje, proto se výška bere z přilehlého okraje. steny = STRtree zdí."""
    t = STRtree(vyhnout)
    out = []
    for p in P:
        w = sirka(p)
        if not .7 < w < NEJ_RAMPA / 1.1 or p.length / 2 < 9 or len(t.query(p, predicate="intersects")):
            continue
        l = osa(p)
        if l is None or l.length < 7:
            continue
        s = np.linspace(0, l.length, max(6, int(l.length / .8)))
        q = shapely.get_coordinates(shapely.line_interpolate_point(l, s))
        d = np.gradient(q, axis=0)
        n = np.c_[-d[:, 1], d[:, 0]] / np.maximum(np.hypot(*d.T), 1e-6)[:, None]
        a, b = vyska(*(q + n * w * .5).T), vyska(*(q - n * w * .5).T)
        if np.median(np.abs(a - b)) / w < .3:            # napříč rovný: výškopis stačí
            continue
        if len(np.unique(steny.query(shapely.points(q), predicate="dwithin", distance=w / 2 + 1.3)[0])) < .6 * len(q):
            continue
        a, b = vyska(*(q + n * (w * .5 + .8)).T), vyska(*(q - n * (w * .5 + .8)).T)
        k = np.sign(np.median(a - b)) or 1.
        dole, nahore = (b, a) if k > 0 else (a, b)
        v = np.median((vyska(*q.T) - dole) / np.maximum(nahore - dole, .3)) < .5
        h = vyska(*(q - n * k * w * (.5 if v else -.5)).T)
        m = np.exp(-((s[:, None] - s[None]) / 5.) ** 2)
        r = np.ones(len(s))
        for _ in range(3):                               # vážené přímky, odlehlé vzorky ztrácejí váhu
            y = np.array([np.polyfit(s - u, h, 1, w=np.sqrt(m[i] * r))[1] for i, u in enumerate(s)])
            r = 1 / (1 + ((h - y) / .25) ** 2)
        out.append(zaplata(p, q, y, id="rampa", osa=l, sklon=float(np.abs(np.diff(y) / np.maximum(np.diff(s), 1e-6)).max())))
    return out


def u_schodu(P, ramena):
    """Zbytek plochy pod střechou, kterou vedou schody: vedle ramene má jeho sklon, za konci je ve výšce prvního a posledního stupně."""
    t = STRtree([r["obrys"] for r in ramena])
    out = []
    for p in P:
        i = t.query(p, predicate="dwithin", distance=.2)
        if not len(i) or p.area > 260:
            continue
        B, Y = [], []
        for r in (ramena[k] for k in i):
            a, b, w = np.asarray(r["a"], float), np.asarray(r["b"], float), r["w"] / 2
            e = (b - a) / max(np.hypot(*(b - a)), 1e-9)
            for u in np.arange(-5, r["L"] + 5.1, .5):
                if u < 0 and np.hypot(*(np.array([r2["b"] for r2 in ramena]) - a).T).min() < 2 or u > r["L"] and np.hypot(*(np.array([r2["a"] for r2 in ramena]) - b).T).min() < 2:
                    continue                             # dál pokračuje další rameno
                for v in (-w, 0, w):
                    B.append(a + e * u + np.array([-e[1], e[0]]) * v)
                    Y.append(np.interp(u, [0, r["L"]], [r["y0"], r["y1"]]) - .04)
        out.append(zaplata(p, np.array(B), Y, id="u schodů"))
    return out


def pole(H, x0, z0, y0=0.):
    """Dvojlineární čtení metrového výškového pole."""
    def f(x, z):
        a, b = np.clip(np.asarray(x) - x0 - .5, 0, H.shape[1] - 1.001), np.clip(np.asarray(z) - z0 - .5, 0, H.shape[0] - 1.001)
        i, j = a.astype(int), b.astype(int)
        u, v = a - i, b - j
        return (H[j, i] * (1 - u) + H[j, i + 1] * u) * (1 - v) + (H[j + 1, i] * (1 - u) + H[j + 1, i + 1] * u) * v - y0
    return f


def main():
    from teren import reseni
    R, S = reseni(), vystup("plochy.pkl")
    syrovy, hotovy = pole(np.load(OUT + "dmr_dnes.npy"), -2304., -1792., 300.), pole(np.load(OUT + "vyska.npy"), X0, Z0)
    dum = [p for k, _, p in S if k == "dum"] + ([q[0] for q in vystup("budovy.pkl")["strechy"]] if os.path.exists(OUT + "budovy.pkl") else [])
    td = STRtree(dum)
    volne = lambda p: sum(dum[j].intersection(p).area for j in td.query(p, predicate="intersects")) < .3 * p.area
    st = [p for k, c, p in S if k == "stavba" and p.area > 1. and volne(p)]
    zdi_ = [p for k, c, p in S if k == "stavba" and c == 602 and p.area > 1.2 and sirka(p) < NEJ_ZED and volne(p)]
    vyh = [r["obrys"].buffer(-.03) for r in R["ramena"]] + [g.buffer(-.03) for g, _ in R["podesty"]] + [m["mostovka"] for m in R["mosty"]]
    A = rampy([p for k, _, p in S if k in ("chodnik", "zpevnena")], syrovy, STRtree([l for _, l in vystup("zdi.pkl")]), vyh + [z["g"].buffer(-.05) for z in R["zaplaty"]])
    ta = STRtree([a["g"] for a in A])

    def vyska(x, z):                                     # u zdi vedle rampy platí její opravená výška
        y = np.array(hotovy(x, z), float)
        if A:
            i, j = ta.query(shapely.points(x, z), predicate="within")
            for k in np.unique(j):
                y[i[j == k]] = vzorky(A[k], np.asarray(x)[i[j == k]], np.asarray(z)[i[j == k]])
        return y
    B = u_schodu(st, R["ramena"])
    hot = {b["g"].wkb for b in B}
    C = zdi([p for p in zdi_ if p.wkb not in hot], vyska, vyh)
    uloz("uzly/uzke.pkl", A + B + C)
    print("ramp mezi zdmi", len(A), "ploch u schodů", len(B), "těles zdí", len(C), "%.0f m2" % sum(c["g"].area for c in C))


if __name__ == "__main__":
    sys.exit(main())
