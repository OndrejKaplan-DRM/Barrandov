"""Železniční nástupiště podle obrysů v mapě (deska nad temenem, hrana, vodicí pás, rampy, přístřešek, tabule) a úrovňové přejezdy v úrovni kolejnic.

postav(O) volá stavby_trat.vlakove_koleje(); O = osy ze zeleznice.osy().
"""
import os
import sys

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely import LineString, Polygon
from shapely.ops import substring

from spolecne import X0, X1, Z0, Z1, vystup
from stavby_stanice import Kolej, pristresek
from stavby_zaklad import CEDULE, G, pochozi, zblizka, zem

# číslo cesty v OSM: jméno stanice, výška hrany nad temenem, přístřešky (x, z)
STANICE = {538574047: ("Praha-Hlubočepy", .38, [(1218, -817)]), 31196079: ("Praha-Žvahov", .38, [(1803, -1363)]), 575016347: ("Praha-Žvahov", .38, [(1793, -1376)]),
           1341550383: ("Praha-Zlíchov", .25, []), 362885276: ("Praha-Holyně", .25, []), 379800533: ("Praha-Braník", .55, [(2110, 607)]), 379800534: ("Praha-Braník", .55, [(2060, 660)])}
HRANA = 1.67                                             # hrana nástupiště od osy koleje
RAMPA = 6.


def obrysy(Z):
    B = shapely.box(X0 + 6, Z0 + 6, X1 - 6, Z1 - 6)
    for g, t in list(zip(Z.osm["plochy"], Z.osm["p_vl"])) + list(zip(Z.osm["cesty"], Z.osm["c_vl"])):
        if t.get("id") in STANICE:
            p = g if g.geom_type == "Polygon" else Polygon(g.coords)
            p = shapely.intersection(p.buffer(0), B)
            if p.area > 20:
                yield max(shapely.get_parts(p), key=lambda q: q.area), *STANICE[t["id"]]


def prejezdy(Z, O, temeno):
    """Vozovka nebo chodník vyjede do výšky kolejnic: panel mezi nimi, panely po stranách a nájezdy; u kolejnic zůstane žlábek."""
    V = [p for d, _, p in vystup("plochy.pkl") if d in ("vozovka", "parkoviste", "chodnik", "zpevnena")]
    tv = shapely.STRtree(V)
    osy = [LineString(o[0]) for o in O]
    n = 0
    for x, z, t in Z.osm["body"]:
        b = shapely.Point(x, z)
        if t.get("railway") not in ("level_crossing", "crossing") or not (X0 + 20 < x < X1 - 20 and Z0 + 20 < z < Z1 - 20):
            continue
        kol = shapely.union_all([shapely.intersection(k, b.buffer(16)) for k in osy if k.distance(b) < 7])
        if kol.is_empty or abs(float(temeno(x, z)) - float(zem(np.array([x]), np.array([z]))[0])) > 1.2:
            continue
        cesty = [g for g, q in zip(Z.osm["cesty"], Z.osm["c_vl"]) if q.get("highway") and g.distance(b) < .5]
        S = [V[i] for i in tv.query(b, predicate="dwithin", distance=1.2)] if t["railway"] == "level_crossing" else []
        S = shapely.union_all([shapely.intersection(p, b.buffer(11)) for p in S]) if S else shapely.union_all([shapely.intersection(g, b.buffer(9)).buffer(1.1, cap_style="flat") for g in cesty])

        def f(u, v):
            d = np.clip((shapely.distance(shapely.points(u, v), kol) - 1.6) / 2.8, 0, 1)
            return (temeno(u, v) - .012) * (1 - d) + (zem(u, v) + .02) * d
        for a, c, barva, druh in ((0, .685, (92, 90, 88), "beton"), (.825, 1.6, (92, 90, 88), "beton"), (1.6, 4.4, (104, 102, 100), "asfalt")):
            p = shapely.intersection(S, shapely.difference(kol.buffer(c, cap_style="flat"), kol.buffer(a, cap_style="flat")) if a else kol.buffer(c, cap_style="flat"))
            p = shapely.union_all([q for q in shapely.get_parts(p) if q.geom_type == "Polygon" and q.area > .05])
            G.b(barva, druh).deska(p, f)
            pochozi(p, f)
        n += 1
    print("přejezdů a přechodů přes trať", n)


def postav(O):
    sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"), "/home/claude/barrandov/gen"]
    from zdroje import Zdroje
    Z = Zdroje()
    K = np.concatenate([P for P, *_ in O])
    Y = np.concatenate([o[1] for o in O])
    kdo = np.concatenate([np.full(len(o[0]), i) for i, o in enumerate(O)])
    t = cKDTree(K)

    def temeno(x, z):
        return Y[t.query(np.c_[np.ravel(x), np.ravel(z)])[1]].reshape(np.shape(x))
    prejezdy(Z, O, temeno)
    n = 0
    for p, jmeno, hor, kryt in obrysy(Z):
        c = shapely.get_coordinates(shapely.segmentize(p.exterior, 4.))
        d, j = t.query(c)
        osy = [i for i in np.unique(kdo[j[d < 5]])]       # koleje, u kterých nástupiště leží
        if not osy:
            print("nástupiště", jmeno, "bez koleje do 5 m")
            continue
        hl = max(osy, key=lambda i: (kdo[j[d < 5]] == i).sum())
        osa = LineString(O[hl][0])
        s = shapely.line_locate_point(osa, shapely.points(c))
        a, b = float(s.min()), float(s.max())
        for i in osy:                                     # dotáhnout k hraně a neležet v průjezdném průřezu
            k = LineString(O[i][0])
            p = shapely.difference(shapely.union(p, shapely.intersection(p.buffer(1.), k.buffer(4.))), k.buffer(HRANA, cap_style="flat"))
        p = max(shapely.get_parts(p.buffer(-.15).buffer(.15, join_style="mitre")), key=lambda q: q.area)

        def vrch(x, z):
            q = shapely.line_locate_point(osa, shapely.points(x, z))
            r = np.clip(np.minimum(q - a, b - q) / RAMPA, 0, 1)
            return np.maximum(temeno(x, z) - .30 + (hor + .30) * r, zem(x, z) + .02 + .03 * r)
        useky = [shapely.intersection(p, substring(osa, u, v).buffer(14, cap_style="flat")) for u, v in ((max(a - 2, 0), a + RAMPA), (a + RAMPA, b - RAMPA), (b - RAMPA, b + 2))]
        kraj = shapely.union_all([LineString(O[i][0]).buffer(HRANA + .32) for i in osy])
        pas = [shapely.union_all([LineString(O[i][0]).buffer(HRANA + w) for i in osy]) for w in (.86, 1.02)]
        for q in useky:
            G.b((172, 166, 156), "dlazba").deska(q, vrch, dolu=.95)
            pochozi(q, vrch)
            with zblizka():
                G.b((196, 192, 184), "beton").deska(shapely.intersection(q, kraj), lambda x, z: vrch(x, z) + .006)
                G.b((222, 220, 212), "hladka").deska(shapely.intersection(q, shapely.difference(pas[1], pas[0])), lambda x, z: vrch(x, z) + .008)
        k = Kolej([(dict(s=np.arange(len(O[hl][0]), dtype=float), P=O[hl][0], y=O[hl][1] - .10), 0, len(O[hl][0]) - 1)])
        st = p.centroid
        for x, z in [*kryt, (st.x, st.y)]:                # přístřešky a uprostřed tabule se jménem
            u = k.stan((x, z))
            i = int(np.argmin(np.abs(k.s - u)))
            e = float((np.array([x, z]) - k.P[i]) @ k.n[i])
            o = 1 if e > 0 else -1
            if (x, z) in kryt:
                pristresek(k, u, lambda v, o=o, e=e: o * (abs(e) + v - 3.6), hor, 6.5, 1.9)
                continue
            q = [k.bod(u + w, o * max(HRANA + 1.7, min(abs(e) + .6, 4.6)), hor) for w in (-1.35, 1.35)]
            with zblizka():
                for v in q:
                    G.b((120, 124, 128), "kov").trubka([v, v + [0, 2.75, 0]], .04, 7)
                G.b((128, 90, 56), "drevo").kvadr(k.bod(u + 6, o * max(HRANA + 1.9, min(abs(e) + .4, 4.4)), hor + .42), k.t[i], 1.8, .06, .42, dno=True)
            m = (q[0] + q[1]) / 2 + [0, 2.35, 0]
            CEDULE.append(dict(t=jmeno, p=m.round(2).tolist(), a=round(float(np.arctan2(-k.t[i][1], k.t[i][0])), 3), d="vlak"))
        n += 1
    print("železničních nástupišť", n)
