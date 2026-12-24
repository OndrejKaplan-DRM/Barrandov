"""Volné střechy, které má model města jako plné domy: čerpací stanice, stříška nad parkováním, vjezd do garáží, pergola a houpačky v parku.

Ověřeno na snímku 5 cm (24. 12. 2026): pod střechou je vidět stín a jízdní pruhy, vedle leží víka nádrží. Dům se vyřadí, zbytek půdorysu mimo střechu
(přilehlý obchod) zůstane jako nízká stavba a střechu na sloupech postaví drobne.py.
"""
import json

import numpy as np
import shapely

from spolecne import O, OUT

STRISKY = {60611417: "pumpa", 383820259: "pumpa", 1045112253: "pumpa", 1240254859: "pumpa", 272781058: "pumpa", 573306487: "strecha", 1467969614: "strecha", 1451379086: "pergola", 905461176: "houpacky"}


def obrysy():
    """{číslo v OSM: (druh, obrys ve scéně)}"""
    U = {u["id"]: u for u in json.load(open(OUT + "uzly/uzly.json", encoding="utf-8"))}
    return {k: (d, shapely.from_wkt(U["pristresek:%d" % k]["obrys"])) for k, d in STRISKY.items() if "pristresek:%d" % k in U}


def vytaz(p, y0, y1):
    """Hranol nad půdorysem p (scéna) → trojúhelníky v UTM."""
    T = []
    bod = lambda q, y: (q[0] + O[0], O[1] - q[1], y + 300)
    for g in shapely.get_parts(p):
        g = shapely.geometry.polygon.orient(g, 1.)
        for r in (g.exterior, *g.interiors):
            c = np.array(r.coords)
            for a, b in zip(c[:-1], c[1:]):
                T += [[bod(a, y0), bod(a, y1), bod(b, y1)], [bod(a, y0), bod(b, y1), bod(b, y0)]]
        for t in shapely.get_parts(shapely.constrained_delaunay_triangles(g)):
            c = np.array(t.exterior.coords)[:3]
            T.append([bod(q, y1) for q in (c if shapely.is_ccw(shapely.LinearRing(c)) else c[::-1])])
    return np.array(T, float)


def uprav(B, A, pudorys):
    """Vyřadí domy pod volnými střechami. pudorys = funkce (trojúhelníky ve scéně → obrys)."""
    for k0, (_, g) in obrysy().items():
        x0, z0, x1, z1 = g.bounds
        for k in list(B):
            q = B[k]
            x, z = q[..., 0] - O[0], O[1] - q[..., 1]
            if x.max() < x0 or x.min() > x1 or z.max() < z0 or z.min() > z1:
                continue
            t = np.stack([x, q[..., 2] - 300, z], -1)
            p = pudorys(t)
            s = p.intersection(g).area
            if not p.area or s < .6 * (p.area + g.area - s):
                continue
            zb = p.difference(g.buffer(.4)).buffer(-1.2).buffer(1.2, join_style="mitre").simplify(.15)
            zb = shapely.MultiPolygon([c for c in shapely.get_parts(zb) if c.geom_type == "Polygon" and c.area > 25])
            del B[k]
            if not zb.is_empty:                          # přilehlý obchod zůstane, výšku má podle střechy nad sebou
                c = t.mean(1)
                m = shapely.contains_xy(zb, c[:, 0], c[:, 2])
                y1 = float(np.percentile(t[m][..., 1], 90)) if m.any() else float(t[..., 1].max())
                B[k] = vytaz(zb, float(t[..., 1].min()), y1)
            else:
                A.pop(k, None)
    return B, A
