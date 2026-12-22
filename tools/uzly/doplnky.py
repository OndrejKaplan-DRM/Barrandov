"""Zpevněné plochy, které v technické mapě ještě nejsou: nové ulice, parkoviště a chodníky.

Osu a šířku dává OpenStreetMap, potvrzení ortofoto (šedá, málo sytá plocha). Co ortofoto nepotvrdí, zůstane, jak bylo.
"""
import numpy as np
import shapely
import shapely.ops
from shapely import STRtree

from mostni import jen_plochy
from zdroje import OUT, uroven

X, Y0, KROK = -1843.2, -1228.8, .4
TVRDE = ("vozovka", "parkoviste", "zpevnena", "chodnik", "trat", "zeleznice", "stavba")
SIRKY = {"trunk": 8., "primary": 8., "secondary": 7.5, "tertiary": 7., "residential": 5.8, "unclassified": 5.5, "living_street": 5., "service": 4.2, "trunk_link": 5., "primary_link": 5., "tertiary_link": 5., "secondary_link": 5., "busway": 3.6}
PESI = {"footway": 2., "pedestrian": 3.5, "cycleway": 2.4, "path": 1.5, "steps": 1.8}


class Orto:
    def __init__(self):
        self.a = np.load(OUT + "orto_04.npy", mmap_mode="r")

    def zpevnene(self, g):
        """Podíl šedých (málo sytých, ne zelených) bodů v ploše; None mimo snímek."""
        if g.is_empty:
            return None
        x0, z0, x1, z1 = g.bounds
        i0, j0, i1, j1 = int((x0 - X) / KROK), int((z0 - Y0) / KROK), int((x1 - X) / KROK) + 1, int((z1 - Y0) / KROK) + 1
        if i0 < 0 or j0 < 0 or i1 >= self.a.shape[1] or j1 >= self.a.shape[0]:
            return None
        A, B = (q.ravel() for q in np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1)))
        m = shapely.contains_xy(g, X + (A + .5) * KROK, Y0 + (B + .5) * KROK)
        if m.sum() < 6:
            return None
        c = np.asarray(self.a[B[m], A[m]], float)        # RGB
        mx, mn = c.max(1), c.min(1)
        s = (mx - mn) / np.maximum(mx, 30)
        zel = c[:, 1] - (c[:, 0] + c[:, 2]) / 2
        return float(np.mean((s < .17) & (zel < 5) | (mx < 62) & (zel < 4)))


def sirka(t, h):
    try:
        return float(str(t.get("width", "")).split()[0])
    except (ValueError, IndexError):
        n = str(t.get("lanes", ""))
        return max(SIRKY.get(h, 5.), int(n) * 3.1) if n.isdigit() else SIRKY.get(h, 5.) if h in SIRKY else PESI.get(h, 2.)


def behy(m):
    """Souvislé úseky pravdivých hodnot: [(první, poslední)]."""
    d = np.flatnonzero(np.diff(np.r_[False, m, False].astype(int)))
    return [(a, b - 1) for a, b in zip(d[::2], d[1::2])]


def ohranicene(P, t, g):
    """Plochy, které zasahují do g, oříznuté na jeho okolí (velké polygony by brzdily)."""
    j = t.query(g, predicate="intersects")
    x0, z0, x1, z1 = g.bounds
    return shapely.union_all([jen_plochy(shapely.make_valid(shapely.clip_by_rect(p, x0 - 1, z0 - 1, x1 + 1, z1 + 1))) for p in P[j]]) if len(j) else shapely.Polygon()


def najdi(Z, S):
    """[(druh, polygon)] nových ploch a přehled v metrech."""
    O = Orto()
    P = np.array([s[2] for s in S], object)
    tv = STRtree(P[[s[0] in TVRDE for s in S]])
    tvrde = P[[s[0] in TVRDE for s in S]]
    dumy = P[[s[0] == "dum" for s in S]]
    td = STRtree(dumy)
    R = shapely.box(-1840, -1225, 1840, 1270)
    out, m = {"vozovka": [], "chodnik": [], "parkoviste": []}, dict(vozovka=0., chodnik=0., parkoviste=0., nepotvrzeno=0.)
    for l, t in Z.cesty(R, lambda t: uroven(t) == 0 and (t.get("highway") in SIRKY or t.get("highway") in PESI) and t.get("covered") != "yes" and not t.get("tunnel")):
        h = t["highway"]
        w = sirka(t, h)
        druh = "vozovka" if h in SIRKY else "chodnik"
        u = np.arange(0, l.length + .5, 1.)              # nepokryté úseky osy po metru
        b = shapely.line_interpolate_point(l, u)
        kr = np.ones(len(u), bool)
        kr[tv.query(b, predicate="dwithin", distance=.6)[0]] = False
        for i0, i1 in behy(kr):
            q = shapely.ops.substring(l, max(0, u[i0] - 1), min(l.length, u[i1] + 1))
            if q.geom_type != "LineString" or q.length < (4 if druh == "vozovka" else 5):
                continue
            z_ = O.zpevnene(q.buffer(max(.7, w / 2 - .5), cap_style="flat"))
            if z_ is None:
                continue
            if z_ < (.52 if druh == "vozovka" else .55):
                m["nepotvrzeno"] += q.length
                continue
            m[druh] += q.length
            out[druh].append(q.buffer(w / 2 + (.0 if druh == "vozovka" else -.05), cap_style="square", join_style="round"))
    o = Z.osm
    for g, t in zip(o["plochy"], o["p_vl"]):
        if t.get("amenity") != "parking" or t.get("parking") in ("multi-storey", "underground") or t.get("building") or not R.contains(g):
            continue
        z = jen_plochy(shapely.difference(g, ohranicene(tvrde, tv, g)))
        for q in shapely.get_parts(z.buffer(-.7).buffer(.7)):
            if q.geom_type == "Polygon" and q.area > 25 and (O.zpevnene(q.buffer(-.4)) or 0) > .5:
                out["parkoviste"].append(q)
                m["parkoviste"] += q.area
    vysl, obs = [], []
    for druh in ("vozovka", "parkoviste", "chodnik"):
        if not out[druh]:
            continue
        U = shapely.union_all(out[druh], grid_size=.01)
        V = []
        U = U.buffer(1.2, quad_segs=6).buffer(-2.4, quad_segs=6).buffer(1.2, quad_segs=6) if druh == "vozovka" else U.buffer(.3).buffer(-.3)
        for q in shapely.get_parts(U):
            q = jen_plochy(shapely.difference(q, shapely.union_all([ohranicene(tvrde, tv, q), ohranicene(dumy, td, q), *[x for x in obs if x.intersects(q)]]), grid_size=.005))
            V += [x for x in shapely.get_parts(q) if x.area > 1.5]
        G = V
        vysl += [(druh, shapely.set_precision(q.simplify(.04), .005)) for q in G]
        obs += G
    return vysl, {k: round(v) for k, v in m.items()}
