"""Potoky, nádrže a mokřady: hladina, která klesá s potokem, a koryto zapuštěné v terénu.

Technická mapa: 500 nádrž, 501 vodní tok (břehy), 502 mokřad nebo okrasná zahrada, tedy ne voda. Osa a směr toku z OSM.
Hladina podél osy: dno výškopisu bez mostků a děr, po proudu už nestoupá. Pro nádrže bez toku jedna výška.
pridej(S) opraví druhy ploch, main() vyrobí potoky.pkl a doplní web/data/voda.json (značka "s"), zahloub(H) sníží koryto o 15 cm pod hladinu.
"""
import json
import sys

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d, grey_closing, grey_opening
from shapely import STRtree
from shapely.geometry import LineString, Polygon

import namesti
from spolecne import OUT, X0, X1, Z0, Z1, uloz, vystup

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

WEB = "/home/claude/barrandov/web/data/voda.json"
VODA_KOD = (500, 501, 504)
# mokřady s volnou hladinou uvnitř: střed → odsazení břehu v metrech
TUNE = {(-1727, -814): 1.7}
# odečteno ze snímku 5 cm (březen 2025): retenční nádrž v novém parku s cestou a kamenným skluzem, skalka s jezírky ve dvoře
PARK = dict(
    voda=[(-1322.1, 684.2), (-1319.4, 682.7), (-1315.4, 683.3), (-1310.8, 685.6), (-1305., 688.8), (-1301.3, 691.4), (-1301.2, 693.8), (-1305., 695.4), (-1310.8, 697.2), (-1315.4, 697.7), (-1318.8, 697.2), (-1321.7, 694.6), (-1323.5, 691.2), (-1323.8, 687.7)],
    cesta=[(-1269.5, 688.2), (-1277.3, 687.7), (-1285.4, 686.5), (-1293.5, 683.9), (-1300.4, 680.8), (-1307.3, 677.4), (-1314.2, 674.7), (-1319.4, 673.7), (-1324.6, 674.9), (-1329., 677.9), (-1331.8, 682.5), (-1332.2, 687.1), (-1331.5, 692.1), (-1329.8, 696.9), (-1326.3, 701.3), (-1322.9, 704.2), (-1320.2, 705.8)],
    skluz=[(-1301.2, 692.3), (-1294.6, 692.1), (-1288.3, 692.1), (-1279.6, 691.6), (-1272.7, 691.8), (-1266.9, 692.5), (-1262.9, 694.6), (-1260.6, 697.5), (-1260.2, 700.2)])
SKALKA = [[(-1037.2, 499.), (-1035.4, 498.6), (-1034., 500.4), (-1034.3, 503.), (-1035.8, 504.2), (-1037., 502.6)], [(-1034.8, 508.), (-1032.8, 507.), (-1030., 508.6), (-1029.6, 510.4), (-1031.6, 511.), (-1034.2, 510.2)]]
PLAZ = [(-676., 746.4), (-665., 747.1), (-667.9, 767.9), (-679.1, 766.4)]                  # pískové hřiště u koupaliště
KAMEN = 794                                              # kamenný zához


def hladka(c, zavri=True):
    """Oblouk body (Catmull–Rom po půl metru)."""
    c = np.array(c, float)
    p = np.vstack([c[-1:], c, c[:2]]) if zavri else np.vstack([2 * c[0] - c[1], c, 2 * c[-1] - c[-2]])
    o = []
    for a, b, d, e in zip(p[:-3], p[1:-2], p[2:-1], p[3:]):
        t = np.linspace(0, 1, max(2, int(np.hypot(*(d - b)) / .8) + 1), endpoint=False)[:, None]
        o.append(.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t ** 2 + (3 * b - a - 3 * d + e) * t ** 3))
    return np.vstack(o + ([] if zavri else [c[-1:]]))


def nove():
    """Plochy, které žádná mapa nezná: [(druh, kód, polygon)], pozdější překrývá dřívější."""
    v = Polygon(hladka(PARK["voda"])).buffer(0)
    return [("hriste", 901, Polygon(PLAZ)), ("chodnik", 798, LineString(hladka(PARK["cesta"], False)).buffer(1.45, cap_style="flat")),
            ("zpevnena", KAMEN, LineString(hladka(PARK["skluz"], False)).buffer(1.2, cap_style="flat")),
            ("zpevnena", KAMEN, v.buffer(1.1)), ("voda", 500, v)] + [("voda", 500, Polygon(hladka(q)).buffer(0)) for q in SKALKA]


def pridej(S):
    """Mokřad je tráva, skalka ve dvoře štěrk; do mozaiky přijdou nové nádrže a cesty."""
    o = []
    for d, k, p in S:
        if d == "voda" and k not in VODA_KOD:
            c = p.centroid
            if abs(c.x + 1034) < 8 and abs(c.y - 505) < 8:
                o.append(("zpevnena", 798, p))
                continue
            t = next((w for q, w in TUNE.items() if abs(c.x - q[0]) < 9 and abs(c.y - q[1]) < 9), None)
            v = p.buffer(-t) if t else Polygon()
            if v.area > 4:
                o += [("voda", 500, q) for q in shapely.get_parts(v)]
                p = shapely.difference(p, v)
            o += [("trava", 402, q) for q in shapely.get_parts(p) if q.geom_type == "Polygon"]
        else:
            o.append((d, k, p))
    for d, k, g in nove():
        t = STRtree(np.array([s[2] for s in o], object))
        j = set(t.query(g, predicate="intersects").tolist())
        n = []
        for i, (d1, k1, p) in enumerate(o):
            if i in j and d1 != "dum":
                n += [(d1, k1, q) for q in shapely.get_parts(shapely.difference(p, g, grid_size=.005)) if q.geom_type == "Polygon" and q.area > .05]
            else:
                n.append((d1, k1, p))
        o = n + [(d, k, g)]
    return o


class Teren:
    def __init__(self):
        self.h = np.load(OUT + "dmr_dnes.npy", mmap_mode="r")

    def __call__(self, P):
        i, j = np.clip((P[..., 0] + 2304).astype(int), 0, self.h.shape[1] - 1), np.clip((P[..., 1] + 1792).astype(int), 0, self.h.shape[0] - 1)
        return self.h[j, i] - 300.


def hladina(l, T, krok=2.):
    """Výška hladiny po dvou metrech podél osy (ve směru toku)."""
    s = np.arange(0, l.length + krok / 2, krok)
    P = shapely.get_coordinates(shapely.line_interpolate_point(l, s))
    t = np.gradient(P, axis=0) if len(P) > 1 else np.array([[1., 0.]])
    t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]
    n = np.c_[-t[:, 1], t[:, 0]]
    h = np.min([T(P + n * v) for v in (-1.6, -.8, 0, .8, 1.6)], 0)
    if len(h) > 5:
        h = grey_closing(grey_opening(h, 9, mode="nearest"), 5, mode="nearest")       # mostek a propustek nahoru, díra dolů
        H, W = [], []                                    # po proudu nestoupá: sdružení sousedů, kteří pořadí porušují
        for v in h:
            H.append(float(v))
            W.append(1)
            while len(H) > 1 and H[-2] < H[-1]:
                a, b = H.pop(), W.pop()
                H[-1] = (H[-1] * W[-1] + a * b) / (W[-1] + b)
                W[-1] += b
        h = gaussian_filter1d(np.repeat(H, W), 1.5, mode="nearest")
    return s, h


def main():
    N, W, _ = geo.osm()
    T = Teren()
    B = shapely.box(X0 + 3, Z0 + 3, X1 - 3, Z1 - 3)
    L = []
    for u, t in W.values():
        if t.get("waterway") in ("stream", "ditch", "drain", "river", "canal") and t.get("tunnel") in (None, "no"):
            c = np.array([N[k][:2] for k in u if k in N])
            if len(c) > 1 and t["waterway"] != "river":
                L += [g for g in shapely.get_parts(shapely.intersection(LineString(c * [1, -1]), B)) if g.geom_type == "LineString" and g.length > 3]
    L = [g for g in shapely.get_parts(shapely.line_merge(shapely.MultiLineString(L), directed=True))]
    pr = [hladina(l, T) for l in L]
    tl = STRtree(L)
    S = vystup("plochy.pkl")
    J = [w for w in json.load(open(WEB, encoding="utf-8")) if not w.get("s")]
    velke = [Polygon([(x, -n) for x, n in w["p"]], [[(x, -n) for x, n in r] for r in w.get("h") or [] if len(r) > 3]).buffer(.5) for w in J]
    hl = [w["y"] + (.55 if len(w["p"]) > 100 or w["y"] < -112 else .12) for w in J]          # stejná hladina jako ve voda.js
    U, tv = shapely.union_all(velke), STRtree(velke)
    pevne = shapely.union_all(np.array([p for d, _, p in S if d in ("vozovka", "chodnik", "parkoviste", "trat", "zeleznice", "dum", "schody")], object), grid_size=.01)
    V = [p for d, _, p in S if d == "voda"]
    reky = [LineString(shapely.get_coordinates(l)).buffer(.55, cap_style="flat") for l in L]
    C = shapely.union_all(np.array(V + reky, object), grid_size=.01)
    C = shapely.difference(shapely.difference(C, U), pevne)
    out, nadrzi, suche = [], 0, 0
    for p in shapely.get_parts(C):
        if p.geom_type != "Polygon" or p.area < 1.5:
            continue
        x0, z0, x1, z1 = p.bounds
        kusy = [p] if max(x1 - x0, z1 - z0) < 70 else [q for i in np.arange(np.floor(x0 / 48), np.ceil(x1 / 48)) for j in np.arange(np.floor(z0 / 48), np.ceil(z1 / 48))
                                                      for q in shapely.get_parts(shapely.intersection(p, shapely.box(i * 48, j * 48, i * 48 + 48, j * 48 + 48)))]
        for q in kusy:
            if q.geom_type != "Polygon" or q.area < .4:
                continue
            q = shapely.segmentize(shapely.simplify(q, .08), 4.)
            c = shapely.get_coordinates(q.exterior)[:-1]
            k = tl.query(q, predicate="dwithin", distance=4.)
            r = tv.query(q, predicate="dwithin", distance=.6)
            if len(r) and (not len(k) or shapely.area(velke[r[0]]) > 2e4):
                Y = np.full(len(c), hl[r[0]])            # pruh u břehu řeky nebo rybníka, který už hladinu má
            elif len(k):                                   # potok: každý bod břehu má výšku nejbližšího místa osy
                m = min(k, key=lambda a: (-shapely.length(shapely.intersection(L[a], q)), shapely.distance(L[a], q)))
                s, h = pr[m]
                Y = np.interp(shapely.line_locate_point(L[m], shapely.points(c)), s, h) + .06
            else:
                g = shapely.points(np.stack(np.meshgrid(np.arange(q.bounds[0], q.bounds[2], .7), np.arange(q.bounds[1], q.bounds[3], .7)), -1).reshape(-1, 2))
                g = shapely.get_coordinates(g[shapely.within(g, q)])
                if len(g) < 4:
                    continue
                if np.subtract(*np.percentile(T(g), [90, 10])) > .5:
                    suche += 1                           # strouha ve svahu bez potoka v mapě: hladina v ní nestojí
                    continue
                Y = np.full(len(c), float(np.percentile(T(g), 20)) + .06)
                nadrzi += 1
            out.append(dict(g=q, y=Y, breh=len(r) > 0))
    out += [dict(g=q, y=y, breh=True) for q, y in namesti.voda()]          # kanál a kašna na náměstí mají vlastní dno ze staveb
    uloz("potoky.pkl", out)
    J += [dict(n="", s=1, y=round(float(q["y"].mean()), 2), p=[[round(float(x), 2), round(float(-z), 2)] for x, z in shapely.get_coordinates(q["g"].exterior)[:-1]], Y=[round(float(v), 2) for v in q["y"]],
               h=[[[round(float(x), 2), round(float(-z), 2)] for x, z in r.coords] for r in q["g"].interiors]) for q in out]
    json.dump(J, open(WEB, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("potoků %d (%.1f km), kusů hladiny %d, %.0f m2, z toho nádrží %d, suchých struh %d" % (len(L), sum(l.length for l in L) / 1000, len(out), sum(q["g"].area for q in out), nadrzi, suche))


def zahloub(H):
    """Dno koryta 15 cm pod hladinou, břeh do půl metru plynule."""
    n = 0
    for q in vystup("potoky.pkl"):
        if q["breh"]:
            continue
        x0, z0, x1, z1 = q["g"].bounds
        i, j = (a.ravel() for a in np.meshgrid(np.arange(int(x0 - X0) - 1, int(x1 - X0) + 3), np.arange(int(z0 - Z0) - 1, int(z1 - Z0) + 3)))
        ok = (i >= 0) & (j >= 0) & (i < H.shape[1]) & (j < H.shape[0])
        i, j = i[ok], j[ok]
        P = shapely.points(i + X0 + .5, j + Z0 + .5)
        d = shapely.distance(P, q["g"])
        m = d < .45
        if not m.any():
            continue
        c = shapely.get_coordinates(q["g"].exterior)[:-1]
        k = STRtree(shapely.points(c)).nearest(P[m])
        y = q["y"][k] - .15 + d[m] * .3
        H[j[m], i[m]] = np.minimum(H[j[m], i[m]], y)
        n += int(m.sum())
    return n


if __name__ == "__main__":
    sys.exit(main())
