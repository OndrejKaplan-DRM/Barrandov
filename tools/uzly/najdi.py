"""Najde všechna místa s více úrovněmi nad sebou a drobné stavby, u kterých pohled shora neříká, jak vypadají.

Výstup uzly.json: [{id, druh, x, z, h, obrys (WKT), zdroje, blizko}], jádro sídliště má blizko = 1.
"""
import collections
import json

import numpy as np
import shapely
from shapely import STRtree

from zdroje import MOSTNI, PODCHODNA, PRUCHOD, UZLY, Zdroje, uroven

JADRO = shapely.box(-1500, -760, 1330, 960)
MALE = {"roof": "pristresek", "carport": "pristresek", "garage": "garaz", "garages": "garaz", "shed": "kulna", "kiosk": "kiosek", "transformer_tower": "trafo", "hut": "kulna", "service": "technicka"}


def shluky(G, mezera):
    """Spojí blízké tvary do shluků: [(sjednocení nafouknuté o mezeru, indexy)]."""
    G = np.array(G, object)
    U = shapely.get_parts(shapely.union_all(shapely.buffer(G, mezera)))
    t = STRtree(U)
    j = t.nearest(shapely.centroid(G)) if len(U) > 1 else np.zeros(len(G), int)
    a, b = t.query(G, predicate="intersects")
    j = dict(zip(a, b))
    o = collections.defaultdict(list)
    for i in range(len(G)):
        o[j[i]].append(i)
    return [(U[k], v) for k, v in o.items()]


def uzel(druh, klic, g, zdroje, **k):
    c = g.centroid if g.geom_type != "MultiPolygon" else shapely.minimum_rotated_rectangle(g).centroid
    b = g.bounds
    h = max(10., .5 * max(b[2] - b[0], b[3] - b[1]) + 8)
    return dict(id="%s:%s" % (druh, klic), druh=druh, x=round(c.x, 1), z=round(c.y, 1), h=round(h, 1), obrys=shapely.to_wkt(shapely.simplify(g, .02), rounding_precision=2),
                plocha=round(g.area, 1), zdroje=zdroje, blizko=int(JADRO.contains(c)), **k)


def main():
    Z = Zdroje()
    U = []
    S, tS = Z.plochy
    druh_pl = np.array([s[0] for s in S])
    mosty = []
    for k, m in Z.mosty.items():
        w = Z.cesty(m["obrys"], lambda t: uroven(t) > 0 and (t.get("highway") or t.get("railway")))
        jm = sorted({a.get("name") or a.get("highway") or a.get("railway") for _, a in w})
        U.append(uzel("most", k, m["obrys"], ["3D model IPR"] + (["OSM"] if w else []), id_mostu=k, jmeno=", ".join(jm)[:80]))
        mosty.append(m["obrys"])
    M = STRtree(mosty)
    # podchody: cesty pod zemí podle OSM, spojené s hranami „tunel“ a „podchod“ z technické mapy
    T = [(l, a) for l, a in Z.cesty(shapely.box(-2100, -1600, 2500, 1300), lambda t: (t.get("highway") or t.get("railway")) and t.get("highway") not in ("proposed", "corridor") and t.get("tunnel") not in (None, "no", "building_passage"))]
    for g, I in shluky([l for l, _ in T], 7.):
        vl = [T[i][1] for i in I]
        kolej = any(a.get("railway") for a in vl)
        o = shapely.union_all([T[i][0].buffer(4.5 if kolej else 2.2, cap_style="flat") for i in I])
        U.append(uzel("tunel" if kolej else "podchod", vl[0]["id"], o, ["OSM"], osm=[a["id"] for a in vl], jmeno=vl[0].get("name", ""), cesta=vl[0].get("highway") or vl[0].get("railway")))
    pod = STRtree([shapely.from_wkt(u["obrys"]) for u in U if u["druh"] in ("podchod", "tunel")])
    # průjezdy, průchody a podloubí: skryté hrany v domech
    L = [l for l in Z.linie[PRUCHOD]]
    dum = STRtree(np.array([s[2] for s in S if s[0] == "dum"], object))
    for g, I in shluky(L, .9):
        o = shapely.union_all([L[i] for i in I])
        c = shapely.convex_hull(o)
        if c.area < 1.5 or len(M.query(c, predicate="intersects")) or len(pod.query(c, predicate="intersects")):
            continue
        d = dum.query(c.buffer(.3), predicate="intersects")
        U.append(uzel("pruchod" if len(d) else "zakryte", "%d_%d" % (c.centroid.x, c.centroid.y), c, ["technická mapa 61810"], v_dome=int(len(d) > 0)))
    # podchodné stavby (značka technické mapy) → plocha, ve které leží
    vid = set()
    for x, z, _ in Z.body.get(PODCHODNA, []):
        for i in tS.query(shapely.Point(x, z), predicate="intersects"):
            if i in vid or S[i][0] not in ("stavba", "dum", "zpevnena"):
                continue
            vid.add(i)
    V = [S[i][2] for i in vid]
    P = []
    for g, I in shluky(V, .15):
        o = shapely.union_all([V[i] for i in I], grid_size=.01)
        P.append(o)
        U.append(uzel("pristresek", "%d_%d" % (o.centroid.x, o.centroid.y), o, ["technická mapa 24040"]))
    # OSM: střechy, garáže, boxy, trafostanice
    tP = STRtree(P)
    o = Z.osm
    for g, t in zip(o["plochy"], o["p_vl"]):
        b, a = t.get("building"), t.get("amenity")
        d = "boxy" if a == "parcel_locker" else "voziky" if a == "trolley_bay" else "trafo" if t.get("power") in ("substation", "transformer") else MALE.get(b) or ("pristresek" if a in ("shelter", "bicycle_parking") and (b or t.get("covered") == "yes") else None)
        if not d or g.is_empty:
            continue
        if d == "pristresek" and len(tP.query(g, predicate="intersects")):
            continue
        U.append(uzel(d, t["id"], g, ["OSM"], jmeno=t.get("name") or t.get("operator") or t.get("brand") or ""))
    for x, z, t in o["body"]:
        a = t.get("amenity")
        d = "boxy" if a == "parcel_locker" or a == "vending_machine" and "parcel" in t.get("vending", "") else "voziky" if a == "trolley_bay" else "trafo" if t.get("power") == "transformer" else "pristresek" if a == "shelter" else None
        if d:
            U.append(uzel(d, t["id"], shapely.box(x - 1.5, z - .5, x + 1.5, z + .5), ["OSM"], jmeno=t.get("operator") or t.get("brand") or t.get("name") or ""))
    seen, V = set(), []
    for u in U:
        if u["id"] in seen:
            u["id"] += "b"
        seen.add(u["id"])
        V.append(u)
    json.dump(V, open(UZLY + "uzly.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    c = collections.Counter((u["druh"], u["blizko"]) for u in V)
    for d in sorted({u["druh"] for u in V}):
        print("%-11s jádro %4d   okolí %4d" % (d, c[d, 1], c[d, 0]))
    return V


if __name__ == "__main__":
    main()
