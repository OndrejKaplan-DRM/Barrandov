"""Úzké pruhy, které metrový výškopis neumí: tělesa opěrných zdí (kód 602) a zbytky ploch kolem schodů.

Zeď nakreslená v technické mapě jako plocha 0,4–2,5 m široká má korunu v jedné rovině s vyšší stranou; plocha kolem schodů pod střechou má sklon schodů.
Z výškopisu s krokem 1 m na nich vycházely hroty a vlny. Rampy a nástupiště mezi zdmi mají výšky zadané přesně (tools/gen2/stanice_tvary.py).
Pustit po teren.py. Výstup uzly/uzke.pkl: záplaty výšek pro tin.py a stavby_zaklad.zem (druh „body“: výška podle blízkých vzorků).
"""
import os
import sys

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely import STRtree

from zdroje import OUT, X0, Z0, vystup  # noqa: I001 (zdroje přidá cestu ke gen2)
from spolecne import uloz  # noqa: E402

NEJ_ZED = 2.6                                            # největší šířka zdi
ZA = 1.2                                                 # jak daleko za koncem schodů má plocha výšku krajního stupně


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
    if not len(d):
        return np.zeros(np.shape(x))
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


def u_schodu(P, ramena, vyska):
    """Zbytek plochy, kterou vedou schody: vedle ramene má jeho sklon, těsně za konci výšku prvního a posledního stupně, dál od schodů platí změřená zem."""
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
            for u in np.arange(-ZA, r["L"] + ZA + .1, .5):
                if u < 0 and np.hypot(*(np.array([r2["b"] for r2 in ramena]) - a).T).min() < 2 or u > r["L"] and np.hypot(*(np.array([r2["a"] for r2 in ramena]) - b).T).min() < 2:
                    continue                             # dál pokračuje další rameno
                for v in (-w, 0, w):
                    B.append(a + e * u + np.array([-e[1], e[0]]) * v)
                    Y.append(np.interp(u, [0, r["L"]], [r["y0"], r["y1"]]) - .04)
        x0, z0, x1, z1 = p.bounds
        D = np.stack(np.meshgrid(np.arange(x0, x1 + .7, .7), np.arange(z0, z1 + .7, .7)), -1).reshape(-1, 2)
        D = D[shapely.dwithin(p, shapely.points(D), .1)]
        D = D[cKDTree(np.array(B)).query(D)[0] > 1.1] if len(D) and len(B) else D[:0]
        B, Y = np.r_[np.array(B).reshape(-1, 2), D], np.r_[Y, vyska(*D.T) if len(D) else []]
        if len(B):
            out.append(zaplata(p, B, Y, id="u schodů"))
    return out


def pole(H, x0, z0, y0=0., krok=1.):
    """Dvojlineární čtení výškového pole s daným krokem."""
    def f(x, z):
        a, b = np.clip((np.asarray(x) - x0) / krok - .5, 0, H.shape[1] - 1.001), np.clip((np.asarray(z) - z0) / krok - .5, 0, H.shape[0] - 1.001)
        i, j = a.astype(int), b.astype(int)
        u, v = a - i, b - j
        return (H[j, i] * (1 - u) + H[j, i + 1] * u) * (1 - v) + (H[j + 1, i] * (1 - u) + H[j + 1, i + 1] * u) * v - y0
    return f


def pasmo_zastavek():
    """Kde mají zastávky tramvaje vlastní zdi (stanice_foto.py): těleso z technické mapy by z nakloněného obkladu vyčnívalo."""
    import koleje
    import stanice_tvary as St
    V = koleje.tvary()
    L = [shapely.LineString(V.xz(w["cara"])).buffer(.35) for w in St.ZULA]
    L += [V.vnitrek(jm).boundary.buffer(2.) for jm in St.ZAREZY] + [V.schody(jm)["obrys"].buffer(1.1) for jm in St.SCHODY]
    from dominanty import PRELIV                         # šachtový přeliv se staví celý (dominanty.py)
    L.append(shapely.Point(PRELIV[:2]).buffer(PRELIV[2] + .5))
    return shapely.union_all(L)


def main():
    from teren import reseni
    R, S = reseni(), vystup("plochy.pkl")
    hotovy = pole(np.load(OUT + "vyska.npy"), X0, Z0)
    dum = [p for k, _, p in S if k == "dum"] + ([q[0] for q in vystup("budovy.pkl")["strechy"]] if os.path.exists(OUT + "budovy.pkl") else [])
    td = STRtree(dum)
    volne = lambda p: sum(dum[j].intersection(p).area for j in td.query(p, predicate="intersects")) < .3 * p.area
    st = [p for k, c, p in S if k == "stavba" and p.area > 1. and volne(p)]
    zdi_ = [p for k, c, p in S if k == "stavba" and c == 602 and p.area > 1.2 and sirka(p) < NEJ_ZED and volne(p)]
    vyh = [r["obrys"].buffer(-.03) for r in R["ramena"]] + [g.buffer(-.03) for g, _ in R["podesty"]] + [m["mostovka"] for m in R["mosty"]]
    B = u_schodu(st, R["ramena"], hotovy)
    hot = {b["g"].wkb for b in B}
    kde = pasmo_zastavek()
    zdi_ = [q for p in zdi_ if p.wkb not in hot for q in (shapely.get_parts(p.difference(kde)) if p.intersects(kde) else [p]) if q.geom_type == "Polygon"]
    C = zdi(zdi_, hotovy, vyh)
    uloz("uzly/uzke.pkl", B + C)
    print("ploch u schodů", len(B), "těles zdí", len(C), "%.0f m2" % sum(c["g"].area for c in C))


if __name__ == "__main__":
    sys.exit(main())
