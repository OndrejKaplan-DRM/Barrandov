"""Kóty a turistická mapa: rozměry domů, šířky ulic, výškové kóty, schody, mosty, značené trasy, místa a síť S-JTSK → vykres_koty.bin (JSON)."""
import collections
import json
import os
import pickle
import sys

import numpy as np
import pyproj
import shapely
import shapely.ops
from shapely import STRtree

from vykres import DATA, KATASTR, O, OUT, WEB, X0, X1, Z0, Z1, Vysky, v_oblasti, vystup

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))       # třídy uložené v reseni.pkl
KCT = {"red": "Č", "blue": "M", "green": "Z", "yellow": "Ž"}


def domy(D):
    """Délka, šířka a výška domu; kóty na stranách, kde nejsou sousedé."""
    G = np.array([d["g"] for d in D], object)
    t = STRtree(G)
    o = []
    for n, d in enumerate(D):
        p = max(getattr(d["g"], "geoms", [d["g"]]), key=lambda a: a.area)
        if p.geom_type != "Polygon" or p.area < 55:
            continue
        r = p.minimum_rotated_rectangle
        if p.area / r.area < .62:
            continue
        c = np.asarray(r.exterior.coords)[:4]
        a, b = c[1] - c[0], c[2] - c[1]
        if np.hypot(*a) < np.hypot(*b):
            a, b = b, a
        L, H, m = np.hypot(*a), np.hypot(*b), c.mean(0)
        e, q = a / L, b / H

        def volno(u, del_, od):
            """Strana, na které kótovací čára neprochází cizím domem: +1 nebo −1, 0 = žádná."""
            v = np.array([-u[1], u[0]])
            for s in (1, -1):
                z = m + v * s * (od + 2.2)
                l = shapely.LineString([z - u * del_ / 2, z + u * del_ / 2])
                if not any(i != n and G[i].intersection(l).length > 1 for i in t.query(l, predicate="intersects")):
                    return s
            return 0
        o.append([n, *np.round([m[0], m[1], np.arctan2(e[1], e[0]), L, H], 2).tolist(), volno(e, L, H / 2), volno(np.array([-e[1], e[0]]), H, L / 2)])
    return o


def ulice(J):
    """Šířka vozovky mezi obrubníky kolmo na osu ulice."""
    V = shapely.union_all([p for d, _, p in vystup("plochy.pkl") if d == "vozovka"], grid_size=.02)
    shapely.prepare(V)
    o = []
    for jm, p in J["ulice"]:
        l = shapely.LineString(p)
        for s in np.arange(28, l.length - 14, 74):
            a, b = np.array(l.interpolate(s - 2).coords[0]), np.array(l.interpolate(s + 2).coords[0])
            c, e = (a + b) / 2, (b - a) / max(np.hypot(*(b - a)), 1e-6)
            n = np.array([-e[1], e[0]])
            g = shapely.intersection(V, shapely.LineString([c - n * 15, c + n * 15]))
            for k in getattr(g, "geoms", [g]):
                if k.geom_type != "LineString" or not 2.4 < k.length < 17 or k.distance(shapely.Point(c)) > 1.2:
                    continue
                m = np.array(k.interpolate(.5, normalized=True).coords[0])
                if any(np.hypot(m[0] - q[0], m[1] - q[1]) < 34 for q in o[-60:]):
                    continue
                # u křižovatky se šířka rychle mění: porovnat o 4 m dál
                w = [shapely.intersection(V, shapely.LineString([c + e * z - n * 15, c + e * z + n * 15])).length for z in (-4, 4)]
                if max(abs(v - k.length) for v in w) < .9:
                    o.append([*np.round([m[0], m[1], np.arctan2(n[1], n[0]), k.length], 2).tolist()])
    return o


def krizovatky(zem):
    s = json.load(open(WEB + "site.json", encoding="utf-8"))
    st = collections.Counter()
    for e in s["edges"]:
        st[e[0]] += 1
        st[e[1]] += 1
    o = []
    for i, n in sorted(enumerate(s["nodes"]), key=lambda a: -st[a[0]]):
        x, z = n[0], -n[1]
        if st[i] > 2 and v_oblasti(x, z, -5) and all(np.hypot(x - a[0], z - a[1]) > 45 for a in o):
            o.append([round(x, 1), round(z, 1), round(float(zem(x, z)) + 300, 2)])
    return o


def schody():
    """Ramena schodišť: počet stupňů × výška / šířka stupně v milimetrech."""
    o = []
    for r in vystup("uzly/reseni.pkl")["vsechna_ramena"]:
        n = max(1, int(round(r["L"] / r["krok"])))
        v = abs(r["y1"] - r["y0"])
        if n < 3 or not v_oblasti(*r["a"], -3):
            continue
        c = (r["a"] + r["b"]) / 2
        o.append([*np.round([c[0], c[1], np.arctan2(r["e"][1], r["e"][0])], 2).tolist(), n, int(round(v / n * 1000)), int(round(r["krok"] * 1000)), round(float(r["w"]), 1), round(float((r["y0"] + r["y1"]) / 2), 2)])
    return o


def mosty(zem):
    o = []
    for m in vystup("uzly/reseni.pkl")["mosty"]:
        p = max(getattr(m["mostovka"], "geoms", [m["mostovka"]]), key=lambda a: a.area)
        r = np.asarray(p.minimum_rotated_rectangle.exterior.coords)
        a, b = sorted((np.hypot(*(r[1] - r[0])), np.hypot(*(r[2] - r[1]))))
        c = p.representative_point()
        if v_oblasti(c.x, c.y) and b > 4:
            o.append([round(c.x, 1), round(c.y, 1), round(b, 1), round(p.area / b, 1)])
    return o


def trasy():
    """Značené trasy KČT, naučné stezky a cyklotrasy z OpenStreetMap."""
    J = json.load(open(DATA + "osm.json", encoding="utf-8"))
    T = pyproj.Transformer.from_crs(4326, 32633, always_xy=True)
    okno = shapely.box(X0, Z0, X1, Z1)
    o = []
    for cl, t in J["rels"].values():
        if t.get("route") not in ("hiking", "foot", "bicycle"):
            continue
        L = []
        for m in cl:
            w = J["ways"].get(str(m[1])) if m[0] == "w" else None
            q = [J["nodes"][str(n)][:2] for n in w[0] if str(n) in J["nodes"]] if w else []
            if len(q) > 1:
                e, n = T.transform(*np.array(q, float).T)
                L.append(np.c_[np.array(e) - O[0], O[1] - np.array(n)])
        if not L:
            continue
        g = shapely.line_merge(shapely.MultiLineString(L)).intersection(okno)
        P = [np.round(np.asarray(a.simplify(.4).coords), 1).tolist() for a in getattr(g, "geoms", [g]) if a.geom_type == "LineString" and a.length > 6]
        if not P:
            continue
        s = t.get("osmc:symbol", "")
        naucna = "naučná" in (t.get("name") or "").lower() or (t.get("name") or "").startswith("NS") or "backslash" in s
        o.append([1 if t["route"] == "bicycle" else 0, "NS" if naucna else KCT.get(s.split(":")[0], "") if t["route"] != "bicycle" else t.get("ref") or "", t.get("name") or t.get("ref") or "", P])
    return o


def jtsk():
    T, Z = pyproj.Transformer.from_crs(32633, 5514, always_xy=True), pyproj.Transformer.from_crs(5514, 32633, always_xy=True)
    r = np.array([[X0, Z0], [X1, Z0], [X1, Z1], [X0, Z1]])
    y, x = T.transform(r[:, 0] + O[0], O[1] - r[:, 1])
    A, B = np.meshgrid(np.arange(np.floor(min(y) / 100) * 100, max(y) + 1, 100), np.arange(np.floor(min(x) / 100) * 100, max(x) + 1, 100))
    e, n = Z.transform(A.ravel(), B.ravel())
    P = np.c_[np.array(e) - O[0], O[1] - np.array(n)]
    k = v_oblasti(P[:, 0], P[:, 1], -4)
    a = np.array(Z.transform(A.ravel()[0] + 100, B.ravel()[0])) - np.array(Z.transform(A.ravel()[0], B.ravel()[0]))
    return dict(uhel=round(float(np.arctan2(-a[1], a[0])), 5), body=[[round(float(p[0]), 1), round(float(p[1]), 1), int(-u), int(-v)] for p, u, v in zip(P[k], A.ravel()[k], B.ravel()[k])])


def main():
    D = pickle.load(open(OUT + "vykres_domy.pkl", "rb"))
    zem = Vysky()
    J = json.load(open(OUT + "vykres_mapa.json", encoding="utf-8"))
    K = dict(domy=domy(D), ulice=ulice(J), vys=krizovatky(zem), schody=schody(), mosty=mosty(zem), trasy=trasy(), jtsk=jtsk(), mista=[p for p in json.load(open(WEB + "site.json", encoding="utf-8"))["poi"] if p[3] and v_oblasti(p[1], p[2])])
    print({k: len(v) for k, v in K.items()}, [t[:3] for t in K["trasy"]][:12])
    with open(WEB + "vykres_koty.bin", "w", encoding="utf-8") as f:
        json.dump(K, f, ensure_ascii=False, separators=(",", ":"))
    print("vykres_koty.bin %.2f MB" % (os.path.getsize(WEB + "vykres_koty.bin") / 1e6))


if __name__ == "__main__":
    sys.exit(main())
