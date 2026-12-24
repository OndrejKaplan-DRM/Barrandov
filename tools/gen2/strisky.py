"""Volné střechy, které má model města jako plné domy: čerpací stanice, stříška nad parkováním, vjezd do garáží, pergola a houpačky v parku.

Ověřeno na snímku 5 cm (24. 12. 2026): pod střechou je vidět stín a jízdní pruhy, vedle leží víka nádrží. Dům se vyřadí, zbytek půdorysu mimo střechu
(přilehlý obchod) zůstane jako nízká stavba a střechu na sloupech postaví drobne.py.
"""
import json

import numpy as np
import shapely

from spolecne import O, OUT

STRISKY = {60611417: "pumpa", 383820259: "pumpa", 1045112253: "pumpa", 1240254859: "pumpa", 272781058: "pumpa", 573306487: "strecha", 1467969614: "strecha", 1451379086: "pergola", 905461176: "houpacky"}


POVRCH = dict(pumpa="beton", strecha="asfalt", pergola="dlazdice", houpacky="mlat")


def obrysy():
    """{číslo v OSM: (druh, obrys ve scéně)}"""
    U = {u["id"]: u for u in json.load(open(OUT + "uzly/uzly.json", encoding="utf-8"))}
    return {k: (d, shapely.from_wkt(U["pristresek:%d" % k]["obrys"])) for k, d in STRISKY.items() if "pristresek:%d" % k in U}


OBLOUK = (-516.4, 1175.)                                  # střed kruhu, kolem kterého stojí houpačky


def srovnej(H, x0, z0):
    """Zem pod houpačkami je rovná jako cesta před nimi; měření povrchu tam vzalo za terén rámy (až o 5 m výš). H = výškové pole po 1 m."""
    i, j = np.meshgrid(np.arange(int(OBLOUK[0] - 28 - x0), int(OBLOUK[0] + 28 - x0)), np.arange(int(OBLOUK[1] - 28 - z0), int(OBLOUK[1] + 28 - z0)))
    dx, dz = i + x0 + .5 - OBLOUK[0], j + z0 + .5 - OBLOUK[1]
    r, a = np.hypot(dx, dz), np.degrees(np.arctan2(dz, dx)) % 360
    m = (a > 203) & (a < 296) & (r > 14.5) & (r < 25.5)
    zaklad = float(np.median(H[j[(r < 14) & (r > 10) & (a > 203) & (a < 296)], i[(r < 14) & (r > 10) & (a > 203) & (a < 296)]]))
    w = np.clip((r - 21.2) / 4.3, 0, 1) * 1.
    w = np.maximum(w, np.clip((np.abs(a - 249.5) - 41) / 5.5, 0, 1))
    n = zaklad + .02 * np.clip(r - 14.5, 0, 7)
    H[j[m], i[m]] = (n * (1 - w) + H[j, i] * w)[m]
    return H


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
