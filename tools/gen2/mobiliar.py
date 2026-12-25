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
from spolecne import OUT, X0, X1, Z0, Z1, vystup  # noqa: E402
from zastavky import zamerene  # noqa: E402

W = "/home/claude/barrandov/web/data/"
TRAMVAJ = np.array([(-647, 176), (-221, -84), (47, -206), (431, -240), (818, -362), (1955, -969)], float)    # zastávky: automaty na jízdenky tam staví stanice_automaty.py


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


def ze_srazu(J, mez=.9, dal=3.2):
    """Předmět zaměřený na hraně opěrné zdi by visel v půli stěny: posune se na nejbližší rovné místo nahoře nebo dole."""
    from scipy.ndimage import map_coordinates
    H = np.load(OUT + "vyska.npy")                       # výšky platí pro středy metrových políček
    vys = lambda x, z: map_coordinates(H, [np.asarray(z) - Z0 - .5, np.asarray(x) - X0 - .5], order=1, mode="nearest")
    a = np.arange(8) * np.pi / 4
    prevyseni = lambda x, z: np.ptp(vys(np.add.outer(x, .7 * np.cos(a)), np.add.outer(z, .7 * np.sin(a))), axis=1)
    R, U = np.meshgrid(np.arange(.4, dal + .1, .2), np.arange(16) * np.pi / 8)
    kx, kz = (R * np.cos(U)).ravel(), (R * np.sin(U)).ravel()
    with open(W + "uzly.json", encoding="utf-8") as f:    # rovné místo smí být i na schodech, ale tam předmět nepatří
        Z = shapely.union_all([shapely.Polygon(np.reshape(q, (-1, 2))).buffer(.05) for q in json.load(f)["zakaz"]])
    shapely.prepare(Z)
    n = {}
    for jm, L in [(k, J[k]) for k in ("lampy", "skrine", "hydranty", "lavicky", "kose")] + [("mob." + k, J["mob"][k]) for k in ("schranky", "tabule", "sloupky") if k in J["mob"]]:
        p = np.array([[o[0], -o[1]] for o in L], float)
        for i in np.flatnonzero(prevyseni(p[:, 0], p[:, 1]) > mez):
            q = prevyseni(p[i, 0] + kx, p[i, 1] + kz)
            c = np.flatnonzero((q < .35) & ~shapely.contains_xy(Z, p[i, 0] + kx, p[i, 1] + kz))
            if len(c):
                k = c[np.argmin(R.ravel()[c])]
                L[i][0], L[i][1] = round(float(p[i, 0] + kx[k]), 2), round(float(-p[i, 1] - kz[k]), 2)
                n[jm] = n.get(jm, 0) + 1
    print("ze zdí a srázů posunuto", n)
    return sum(n.values())


def presne_vysky(J, mez=.12):
    """Aplikace má pro předměty hrubou síť výšek po 2 m; u zdí a srázů se liší až o metry. Kde se liší o víc než mez, dostane předmět přesnou výšku: J["vys"] = [[x, n, y]]."""
    from scipy.ndimage import map_coordinates
    H, tr = np.load(OUT + "vyska.npy"), np.load(OUT + "trida.npy")
    P = np.pad(H, 1, mode="edge")
    R = ((P[:-1, :-1] + P[1:, :-1] + P[:-1, 1:] + P[1:, 1:]) / 4)[::2, ::2]            # totéž, co ukládá rastry.py
    L = [o for k in ("lampy", "skrine", "hydranty", "lavicky", "kose", "trideny", "stozary", "sachty", "vpusti", "znacky") for o in J.get(k, ())] + [o for M in J["mob"].values() for o in M]
    p = np.array([[o[0], -o[1]] for o in L if isinstance(o[0], (int, float))], float)
    p = p[(p[:, 0] > X0 + 3) & (p[:, 0] < X1 - 3) & (p[:, 1] > Z0 + 3) & (p[:, 1] < Z1 - 3)]
    a = map_coordinates(H, [p[:, 1] - Z0 - .5, p[:, 0] - X0 - .5], order=1)
    b = map_coordinates(R, [(p[:, 1] - Z0) / 2, (p[:, 0] - X0) / 2], order=1, mode="nearest")
    t = tr[((p[:, 1] - Z0) * 2).astype(int), ((p[:, 0] - X0) * 2).astype(int)]
    k = np.abs(a - b) > mez
    y = a + np.where((t == 3) | (t == 5), 0., .12)
    J["vys"] = [[round(float(q[0]), 2), round(float(-q[1]), 2), round(float(v), 2)] for q, v in zip(p[k], y[k])]
    print("přesných výšek předmětů", len(J["vys"]), "z", len(p), "největší rozdíl %.1f m" % np.abs(a - b).max())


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
        elif a == "vending_machine" and t.get("vending") == "parking_tickets":
            k = "parkomaty"
        elif a == "vending_machine" and "tickets" in t.get("vending", "") and min(np.hypot(*(p - q)) for q in TRAMVAJ) > 60:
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
    M, stoji = {}, [(o[0], -o[1]) for o in L]
    for k in ("kola", "schranky", "automaty", "parkomaty", "psi", "nabijecky", "pitko", "stoly", "ohniste", "tabule", "rozcestniky", "bloky", "krize"):
        o = []
        for p, t in nove(k, [], 1.):
            q, a = k_ceste(O, p, 1.1)
            if O.druh(q) in ("vozovka", "dum", "trat", "voda") and k != "bloky":
                continue
            podel = np.array([math.cos(a), -math.sin(a)])       # dva předměty ve stejném bodě mapy: druhý se posune podél cesty
            for d in (0, 1.3, -1.3, 2.4, -2.4):
                if min(np.hypot(q[0] + podel[0] * d - x, q[1] + podel[1] * d - z) for x, z in stoji) > 1.1 and O.druh(q + podel * d) not in ("vozovka", "dum", "trat", "voda"):
                    q = q + podel * d
                    break
            stoji.append((float(q[0]), float(q[1])))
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
    ze_srazu(J)
    with open(f, "w", encoding="utf-8") as h:
        json.dump(J, h, ensure_ascii=False, separators=(",", ":"))
    print("doplněno", pocty, "nové", {k: len(v) for k, v in M.items()})
    # dopravní značky a vybavení hřišť píšou do téhož souboru, proto běží hned po mobiliáři (jinak by je další přepočet smazal)
    import hriste
    import svisle
    svisle.main()
    hriste.main()
    J = json.load(open(f, encoding="utf-8"))
    presne_vysky(J)
    with open(f, "w", encoding="utf-8") as h:
        json.dump(J, h, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
