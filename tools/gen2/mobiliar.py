"""Mobiliář ulic na skutečných místech a správně natočený: lavičky, koše, stojany na kola, sloupky, tabule, schránky, závory…

Zdroje: OSM (prosinec 2026), sloupky z technické mapy (74110). Lavička se dívá k nejbližší cestě, skříň a kontejnery stojí podél hrany,
u které jsou zaměřené. Čte a doplňuje web/data/objekty.json (až po uzly/predmety.py); nové druhy jsou v klíči „mob“: {druh: [[x, n, úhel, …]]}.
Úhel: místní +z předmětu míří do (sin a, cos a) v osách scény x, z.
"""
import json
import math
import sys

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString, Point

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

import namesti  # noqa: E402
from spolecne import X0, X1, Z0, Z1, vystup  # noqa: E402
from zastavky import zamerene  # noqa: E402

W = "/home/claude/barrandov/web/data/"


class Okoli:
    """Nejbližší cesta, hrana zpevněné plochy a zákaz stání předmětů."""

    def __init__(self):
        S = vystup("plochy.pkl")
        self.G = np.array([p for _, _, p in S], object)
        self.D = np.array([d for d, _, _ in S])
        self.t = STRtree(self.G)
        J = json.load(open(W + "site.json", encoding="utf-8"))
        self.C = np.array([LineString([(x, -n) for x, n in e[3]]) for e in J["pe"] if len(e[3]) > 1], object)
        self.tc = STRtree(self.C)
        H = [shapely.segmentize(shapely.boundary(g), 25) for g, d in zip(self.G, self.D) if d in ("chodnik", "vozovka", "parkoviste", "zpevnena")]
        c = [shapely.get_coordinates(q) for h in H for q in shapely.get_parts(h)]
        self.u = np.concatenate([np.stack([q[:-1], q[1:]], 1) for q in c])
        self.th = STRtree(shapely.linestrings(self.u))

    def druh(self, p):
        i = self.t.query(Point(p), predicate="within")
        return self.D[i[0]] if len(i) else "mimo"

    def cesta(self, p, dosah=7.):
        """Vektor k nejbližší cestě a její směr."""
        j = self.tc.query_nearest(Point(p), max_distance=dosah, all_matches=False)
        if not len(j):
            return None
        l = self.C[j[0]]
        s = l.project(Point(p))
        q = np.asarray(l.interpolate(s).coords[0])
        a, b = np.asarray(l.interpolate(max(0, s - .5)).coords[0]), np.asarray(l.interpolate(s + .5).coords[0])
        return q - p, (b - a) / max(np.hypot(*(b - a)), 1e-9)

    def hrana(self, p, dosah=5.):
        """Směr nejbližší hrany zpevněné plochy a vektor k ní."""
        j = self.th.query_nearest(Point(p), max_distance=dosah, all_matches=False)
        if not len(j):
            return None
        a, b = self.u[j[0]]
        d = (b - a) / max(np.hypot(*(b - a)), 1e-9)
        q = a + d * np.clip((p - a) @ d, 0, np.hypot(*(b - a)))
        return d, q - p


def uhel(d):
    return round(math.atan2(d[0], d[1]), 3)


def k_ceste(O, p, odstup=1.35):
    """Předmět vedle cesty, čelem k ní; stojí-li na její ose, posune se ke kraji."""
    r = O.cesta(p)
    if r is None:
        h = O.hrana(p)
        return p, uhel(h[1]) if h and np.hypot(*h[1]) > .05 else 0.
    v, d = r
    l = np.hypot(*v)
    n = np.array([-d[1], d[0]])
    if l < .5 * odstup:
        s = 1 if (-v) @ n >= 0 else -1
        p = p + v + n * s * odstup
        return p, uhel(-n * s)
    return p, uhel(v)


def main():
    f = W + "objekty.json"
    J = json.load(open(f, encoding="utf-8"))
    O = Okoli()
    N, _, _ = geo.osm()
    U = {}
    for x, n, t in N.values():
        if not t or not (X0 + 3 < x < X1 - 3 and Z0 + 3 < -n < Z1 - 3) or t.get("level") not in (None, "0") or t.get("indoor") == "yes":
            continue
        p = np.array([x, -n], float)
        if O.druh(p) == "dum":
            continue
        a, k = t.get("amenity"), None
        if a == "bench":
            k = "lavicky"
        elif a == "waste_basket":
            k = "kose"
        elif a == "recycling" and t.get("recycling_type") != "centre":
            k = "trideny"
        elif a == "bicycle_parking":
            k = "kola"
        elif a == "post_box":
            k = "schranky"
        elif a == "vending_machine" and "tickets" in t.get("vending", ""):
            k = "automaty"
        elif a == "vending_machine" and "excrement" in t.get("vending", ""):
            k = "psi"
        elif a == "charging_station":
            k = "nabijecky"
        elif a == "drinking_water":
            k = "pitko"
        elif t.get("leisure") == "picnic_table":
            k = "stoly"
        elif t.get("leisure") == "firepit":
            k = "ohniste"
        elif t.get("information") in ("board", "map", "stele"):
            k = "tabule"
        elif t.get("information") == "guidepost":
            k = "rozcestniky"
        elif t.get("barrier") == "bollard":
            k = "sloupky"
        elif t.get("barrier") == "lift_gate":
            k = "zavory"
        elif t.get("barrier") in ("block", "jersey_barrier"):
            k = "bloky"
        elif t.get("historic") == "wayside_cross":
            k = "krize"
        if k:
            U.setdefault(k, []).append((p, t))

    def nove(k, stare, mez):
        """Prvky z mapy, které v zaměření do mez metrů nejsou, a ani mezi sebou nejsou dvakrát."""
        S = [np.array([o[0], -o[1]]) for o in stare]
        out = []
        for p, t in U.get(k, []):
            if all(np.hypot(*(p - q)) > mez for q in S):
                S.append(p)
                out.append((p, t))
        return out
    pocty = {}
    # lavičky a koše, které už v aplikaci jsou: doplnit a natočit
    L = [[*o] for o in J["lavicky"]]
    for o in L:
        p, a = k_ceste(O, np.array([o[0], -o[1]]), .9)
        o[2] = round(a + math.pi / 2, 3)
    for p, t in nove("lavicky", L, 1.7):
        q, a = k_ceste(O, p)
        try:
            a = uhel([math.sin(math.radians(float(t["direction"]))), -math.cos(math.radians(float(t["direction"])))]) if t.get("direction") else a
        except ValueError:
            pass
        if O.druh(q) in ("vozovka", "parkoviste", "dum", "trat", "voda"):
            q = p
        if O.druh(q) in ("vozovka", "dum", "trat", "voda"):
            continue
        L.append([round(float(q[0]), 1), round(float(-q[1]), 1), round(a + math.pi / 2, 3)])
    for x, z, a in namesti.lavicky():
        if min(math.hypot(o[0] - x, -o[1] - z) for o in L) > 1.2:
            L.append([x, -z, round(a + math.pi / 2, 3)])
    pocty["lavicky"] = (len(J["lavicky"]), len(L))
    J["lavicky"] = L
    K = [[*o] for o in J["kose"]]
    for p, t in nove("kose", K, 2.):
        q, _ = k_ceste(O, p, 1.2)
        if O.druh(q) not in ("vozovka", "dum", "trat", "voda"):
            K.append([round(float(q[0]), 1), round(float(-q[1]), 1)])
    pocty["kose"] = (len(J["kose"]), len(K))
    J["kose"] = K
    # kontejnery a skříně podél hrany, čelem ven od domu k cestě
    for k in ("trideny", "skrine"):
        V = [[o[0], o[1]] for o in J[k]]
        if k == "trideny":
            V += [[round(float(p[0]), 1), round(float(-p[1]), 1)] for p, t in nove(k, V, 9.) if O.druh(p) not in ("vozovka", "dum", "trat")]
        for o in V:
            p = np.array([o[0], -o[1]])
            h = O.hrana(p)
            if h is None:
                o.append(0.)
                continue
            d, v = h
            n = np.array([-d[1], d[0]])
            o.append(uhel(n if n @ v >= 0 else -n))
        pocty[k] = (len(J[k]), len(V))
        J[k] = V
    # nové druhy
    M = {}
    for k in ("kola", "schranky", "automaty", "psi", "nabijecky", "pitko", "stoly", "ohniste", "tabule", "rozcestniky", "bloky", "krize"):
        o = []
        for p, t in nove(k, [], 1.):
            q, a = k_ceste(O, p, 1.1)
            if O.druh(q) in ("vozovka", "dum", "trat", "voda") and k != "bloky":
                continue
            o.append([round(float(q[0]), 1), round(float(-q[1]), 1), a] + ([max(1, min(8, int(float(t.get("capacity", 6) or 6)) // 2))] if k == "kola" else []))
        M[k] = o
    B = [p for p in zamerene(74110)] + [p for p, _ in U.get("sloupky", [])]
    o = []
    for p in B:
        if X0 < p[0] < X1 and Z0 < p[1] < Z1 and all(np.hypot(p[0] - q[0], p[1] + q[1]) > .7 for q in o) and O.druh(p) not in ("dum", "trat", "voda"):
            o.append([round(float(p[0]), 2), round(float(-p[1]), 2), 0.])
    M["sloupky"] = o
    # závory napříč vjezdem: směr ulice z nejbližší osy
    E = np.array([LineString([(x, -n) for x, n, *_ in e[7]]) for e in json.load(open(W + "site.json", encoding="utf-8"))["edges"]], object)
    te = STRtree(E)
    o = []
    for p, t in U.get("zavory", []):
        j = te.query_nearest(Point(p), max_distance=8, all_matches=False)
        if not len(j):
            continue
        l = E[j[0]]
        s = l.project(Point(p))
        a, b = np.asarray(l.interpolate(max(0, s - .5)).coords[0]), np.asarray(l.interpolate(s + .5).coords[0])
        d = (b - a) / max(np.hypot(*(b - a)), 1e-9)
        q = np.asarray(l.interpolate(s).coords[0]) + np.array([-d[1], d[0]]) * 2.1
        o.append([round(float(q[0]), 1), round(float(-q[1]), 1), uhel(d)])
    M["zavory"] = o
    J["mob"] = M
    with open(f, "w", encoding="utf-8") as h:
        json.dump(J, h, ensure_ascii=False, separators=(",", ":"))
    print("doplněno", pocty, "nové", {k: len(v) for k, v in M.items()})
    # dopravní značky a vybavení hřišť píšou do téhož souboru, proto běží hned po mobiliáři (jinak by je další přepočet smazal)
    import hriste
    import svisle
    svisle.main()
    hriste.main()


if __name__ == "__main__":
    main()
