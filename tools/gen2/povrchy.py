"""Přiřadí plochám materiál a připraví snížené obrubníky. (první verze: podle tříd a OSM)"""
import sys

import numpy as np
import shapely
from shapely import STRtree

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

from mat import M  # noqa: E402
from spolecne import X0, X1, Z0, Z1, uloz, vystup  # noqa: E402

POVRCH = {"asphalt": "chodnik", "paving_stones": "parketa", "concrete": "beton", "concrete:plates": "beton", "sett": "kostky", "cobblestone": "kostky", "unhewn_cobblestone": "kostky",
          "compacted": "mlat", "fine_gravel": "mlat", "gravel": "mlat", "unpaved": "mlat", "dirt": "hlina", "ground": "hlina", "grass": "trava", "earth": "hlina", "sand": "pisek"}


def osm_cesty():
    N, W, R = geo.osm()
    L, A = [], []
    for i, (n, t) in W.items():
        h = t.get("highway")
        if not h or h in ("proposed", "construction", "corridor") or t.get("area") == "yes":
            continue
        p = geo.pts(N, W[i])
        if len(p) < 2:
            continue
        p = np.c_[p[:, 0], -p[:, 1]]
        if p[:, 0].max() < X0 or p[:, 0].min() > X1 or p[:, 1].max() < Z0 or p[:, 1].min() > Z1:
            continue
        L.append(shapely.LineString(p))
        A.append(dict(t, id=i))
    return np.array(L, object), A


def trat_materialy(out):
    """Tramvajové těleso: rozdělit podle staničení na štěrk, trávník, dlažbu a kostky."""
    from koleje import TYPY, typ_v
    from scipy.spatial import cKDTree
    A = vystup("osy.pkl")["A"]
    t = cKDTree(A["P"])
    d = np.gradient(A["P"], axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    rezy = []
    for m, _ in TYPY[:-1]:
        i = int(np.searchsorted(A["s"], m))
        n = np.array([-d[i, 1], d[i, 0]])
        rezy.append(shapely.LineString([A["P"][i] - n * 14, A["P"][i] + n * 14]))
    R = shapely.union_all(rezy)
    o = []
    for m, p in out:
        if m != M["sterk"] or p.distance(shapely.Point(A["P"][0])) > 9000:
            o.append((m, p))
            continue
        if shapely.distance(p, shapely.LineString(A["P"][::10])) > 20:
            o.append((m, p))
            continue
        for q in shapely.get_parts(shapely.polygonize([shapely.union_all([shapely.boundary(p), R.intersection(p.buffer(.01))], grid_size=.004)])):
            c = q.representative_point()
            if not p.contains(c):
                continue
            r, i = t.query([c.x, c.y])
            o.append((M[typ_v(A["s"][i])] if r < 9 else m, q))
    return o


def pred_portaly(out):
    """Mezi patami panelů před portálem vede až k ústí tunelu jen trať (mapa tam nechává proužek trávníku)."""
    from koleje import Clony, PORTALY, typ_v
    C = Clony(vystup("osy.pkl"))
    for s0, s1, *_ in PORTALY:
        for a, b in ((s0 - 19, s0 + .18), (s1 - .18, s1 + 19)):
            m = (C.s >= a) & (C.s <= b)
            g = shapely.Polygon(np.r_[C.p[m] + C.n[m] * 2.95, (C.p[m] + C.n[m] * (C.eb[m] - 2.95)[:, None])[::-1]]).buffer(0)
            o = []
            for k, p in out:
                if p.intersects(g):
                    o += [(k, q) for q in shapely.get_parts(shapely.difference(p, g, grid_size=.002)) if q.geom_type == "Polygon" and q.area > .01]
                else:
                    o.append((k, p))
            out = o + [(M[typ_v((a + b) / 2)], q) for q in shapely.get_parts(shapely.set_precision(g, .002))]
    return out


def pod_mosty(S):
    """Plochy „stavba“ pod mosty a lávkami rozdělit na to, co pod nimi skutečně vede: spojí protilehlé konce silnic, tratí a chodníků."""
    import pickle
    from spolecne import DATA
    F = []
    for i, a, p, q in pickle.load(open(DATA + "mosty3d.pkl", "rb")):
        for u, v in zip(q, q[1:] + [len(p)]):
            r = p[u:v][:, [0, 2]]
            if len(r) > 2:
                g = shapely.Polygon(r).buffer(0)
                if g.area > .5:
                    F.append(g)
    F = STRtree(F)
    P = np.array([s[2] for s in S], object)
    T_ = np.array([s[0] for s in S])
    t = STRtree(P)
    out, n = [], 0
    for k, (typ, kod, p) in enumerate(S):
        if typ != "stavba" or not len(F.query(p.buffer(-.3), predicate="intersects")):
            out.append((typ, kod, p))
            continue
        n += 1
        zb = p
        for c in ("trat", "vozovka", "chodnik"):
            j = t.query(p.buffer(.3), predicate="intersects")
            j = j[(T_[j] == c) | (T_[j] == "parkoviste") & (c == "vozovka")]
            if not len(j):
                continue
            h = shapely.intersection(shapely.boundary(p), shapely.union_all(P[j]).buffer(.12))
            h = [g for g in shapely.get_parts(shapely.line_merge(h) if h.geom_type == "MultiLineString" else h) if g.length > .8]
            hot = set()
            for d, a, b in sorted((h[a].distance(h[b]), a, b) for a in range(len(h)) for b in range(a)):
                if a in hot or b in hot or d < 1 or d > 70:
                    continue
                o = shapely.union_all([h[a], h[b]]).convex_hull
                s_ = min(h[a].length, h[b].length)
                if not .55 < o.area / max(s_ * d, 1e-6) < 1.8 or max(h[a].length, h[b].length) > 2.6 * s_:
                    continue
                q = shapely.intersection(o, zb)
                q = shapely.union_all([g for g in shapely.get_parts(q) if g.geom_type == "Polygon" and g.area > .3])
                if q.is_empty:
                    continue
                hot |= {a, b}
                out += [(c, {"trat": 705, "vozovka": 701, "chodnik": 702}[c], g) for g in shapely.get_parts(q)]
                zb = shapely.difference(zb, q)
        for g in shapely.get_parts(zb):                  # zbytek (svahy pod mostem) převezme povrch, se kterým sousedí nejdelší hranou
            if g.geom_type != "Polygon" or g.area <= .02:
                continue
            o = {}
            j = t.query(g.buffer(.3), predicate="intersects")
            for q in j:
                if q != k and T_[q] in ("trava", "les", "pole", "zpevnena", "vozovka", "chodnik", "parkoviste"):
                    c = {"parkoviste": "vozovka", "pole": "trava"}.get(T_[q], T_[q])
                    o[c] = o.get(c, 0) + shapely.intersection(shapely.boundary(g), P[q].buffer(.15)).length
            if "trava" in o or "les" in o:
                o = {c: v for c, v in o.items() if c in ("trava", "les")}
            c = max(o, key=o.get) if o else "zpevnena"
            out.append((c, {"trava": 401, "les": 200, "vozovka": 701, "chodnik": 702}.get(c, 0), g))
    print("rozděleno ploch pod mosty", n)
    return out


def main():
    S = pod_mosty(vystup("plochy.pkl"))
    L, A = osm_cesty()
    pesi = np.array([a["highway"] in ("footway", "path", "pedestrian", "steps", "cycleway", "platform", "living_street") for a in A])
    vuz = np.array([a["highway"] not in ("footway", "path", "pedestrian", "steps", "cycleway", "platform") for a in A])
    tp = STRtree(L)
    P = np.array([s[2] for s in S], object)
    out = []
    qi, qj = tp.query(P, predicate="intersects")
    od = np.searchsorted(qi, np.arange(len(P) + 1))
    for k, (t, kod, p) in enumerate(S):
        w = qj[od[k]:od[k + 1]]
        m = {"trava": "trava", "les": "les", "pole": "pole", "vozovka": "asfalt", "parkoviste": "asfalt", "chodnik": "chodnik", "trat": "sterk", "zpevnena": "beton",
             "hriste": "umela", "voda": "dno", "stavba": "beton", "dum": "beton", "zeleznice": "sterk"}.get(t)
        if t in ("chodnik", "zpevnena") and len(w):
            h = {}
            for q in w[pesi[w]]:
                s = POVRCH.get(A[q].get("surface", ""))
                if s:
                    h[s] = h.get(s, 0) + L[q].intersection(p).length
            if h:
                m = max(h, key=h.get)
        if t == "vozovka" and len(w):
            h = {}
            for q in w[vuz[w]]:
                s = POVRCH.get(A[q].get("surface", ""))
                if s:
                    h[s] = h.get(s, 0) + L[q].intersection(p).length
            if h:
                x = max(h, key=h.get)
                m = {"chodnik": "asfalt"}.get(x, x)
        out.append((M[m], p))
    out = pred_portaly(trat_materialy(out))
    uloz("povrchy.pkl", out)
    R = shapely.union_all(P[[s[0] in ("vozovka", "parkoviste") for s in S]], grid_size=.01)
    hr = shapely.boundary(R)
    sn = []
    for g, a in zip(L, A):
        x = shapely.intersection(g, hr)
        if x.is_empty:
            continue
        pe = a["highway"] in ("footway", "path", "cycleway", "steps", "pedestrian")
        r = 1.9 if a.get("footway") == "crossing" or a.get("crossing") else 1.2 if pe else 3.0
        sn += [(c[0], c[1], r) for c in shapely.get_coordinates(x)]
    uloz("snizeni.pkl", np.array(sn))
    print("ploch", len(out), "snížení", len(sn))


if __name__ == "__main__":
    main()
