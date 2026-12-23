"""Svislé dopravní značky podle skutečné sítě ulic a pravidel umístění (zásady TP 65) → objekty.json „znacky“.

Technická mapa značky nevede. Kde značka stojí, plyne z toho, co o ulicích víme: přechody ze snímku, třídy ulic a křižovatky, jednosměrky,
zóny 30 a obytné zóny, rychlosti, kruhové objezdy, slepé ulice, prahy a stopky z mapy OSM. Značka stojí vpravo ve směru jízdy, půl metru
od kraje skutečné vozovky, čelem k řidiči. Zápis: [x, n, úhel, [kódy shora dolů], druh sloupku]; druh 1 = nízký na ostrůvku.
"""
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely import STRtree
from shapely.geometry import LineString

from spolecne import OUT, T, X0, X1, Z0, Z1, vystup

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

WEB = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
STOJI = {T[k] + 1 for k in ("trava", "chodnik", "zpevnena", "ostatni", "lem", "obrubnik", "piskoviste", "cesta", "hriste", "pole", "les")}
OSTROV = {T[k] + 1 for k in ("trava", "chodnik", "zpevnena", "ostatni")}


class Ulice:
    """Jedna hrana sítě: osa po půl metru, kraje vozovky a vlastnosti z mapy."""

    def __init__(self, i, e, tg):
        self.i, self.a, self.b, self.tr, self.ow, self.v = i, e[0], e[1], e[2], e[4], e[5]
        q = np.array([[p[0], -p[1]] for p in e[7]], float)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        self.L = float(s[-1])
        n = max(3, int(self.L * 2) + 1)
        self.s = np.linspace(0, self.L, n)
        self.P = np.c_[np.interp(self.s, s, q[:, 0]), np.interp(self.s, s, q[:, 1])]
        k = np.array([[-p[3], p[4]] if len(p) > 4 else [e[11] / 2] * 2 for p in e[7]], float)
        self.kr = np.c_[np.interp(self.s, s, k[:, 0]), np.interp(self.s, s, k[:, 1])]
        t = np.gradient(self.P, axis=0)
        self.t = t / np.maximum(np.hypot(*t.T)[:, None], 1e-9)
        self.w, self.most, self.tg = e[11], bool(e[10]), tg
        h = tg.get("highway")
        r30 = "30" in (tg.get("zone:maxspeed", "") + tg.get("source:maxspeed", "")) or tg.get("source:maxspeed") == "zone"
        self.zona = 2 if h == "living_street" or self.tr == 1 else 1 if r30 or (self.tr == 2 and self.v == 30) else 0
        self.kruh = tg.get("junction") == "roundabout"

    def bod(self, s, smer):
        """Poloha na ose, směr jízdy a vzdálenost pravého kraje; s se měří od začátku jízdy."""
        s = s if smer > 0 else self.L - s
        k = int(np.clip(round(s / max(self.L, 1e-6) * (len(self.s) - 1)), 0, len(self.s) - 1))
        return self.P[k], self.t[k] * smer, self.kr[k, 1 if smer > 0 else 0], k


class Znacky:
    def __init__(self):
        self.r = np.load(OUT + "trida.npy", mmap_mode="r")
        self.o = []
        self.nejde = 0

    def trida(self, x, z):
        i, j = int((x - X0) * 2), int((z - Z0) * 2)
        return int(self.r[j, i]) if 0 <= i < self.r.shape[1] and 0 <= j < self.r.shape[0] else 0

    def dej(self, u, s, smer, kody, sirka=.7, vlevo=False, celem=1, posuny=(0, -1.5, 1.5, -3, 3, -5, 5)):
        """Značka u ulice u ve vzdálenosti s od začátku jízdy; celem = 1 proti řidiči, −1 po směru (pro protijedoucí)."""
        for ds in posuny:
            if not 0 <= s + ds <= u.L:
                continue
            p, t, kr, k = u.bod(s + ds, smer)
            n = np.array([-t[1], t[0]]) * (-1 if vlevo else 1)
            if vlevo:
                kr = u.kr[k, 0 if smer > 0 else 1]
            for d in (.5, .8, 1.2, 1.8, 2.6):
                x, z = p + n * (kr + d + sirka / 2)
                if self.trida(x, z) in STOJI and self.trida(*(p + n * (kr + d - .1))) != T["vozovka"] + 1:
                    self.o.append([x, z, float(np.arctan2(-t[0] * celem, -t[1] * celem)), list(kody), 0])
                    return True
        self.nejde += 1
        return False

    def sloucit(self):
        """Značky stejného směru do dvou a půl metru patří na jeden sloupek, nejvýš tři."""
        P = np.array([q[:2] for q in self.o])
        A = np.array([q[2] for q in self.o])
        pryc = set()
        for i, j in sorted(cKDTree(P).query_pairs(2.6)):
            if i in pryc or j in pryc or self.o[i][4] or self.o[j][4] or np.cos(A[i] - A[j]) < .8:
                continue
            k = self.o[i][3] + [q for q in self.o[j][3] if q not in self.o[i][3]]
            if len(k) <= 3:
                self.o[i][3] = sorted(k, key=PORADI.get)
                pryc.add(j)
        self.o = [q for i, q in enumerate(self.o) if i not in pryc]


# pořadí na sloupku shora: přednost, výstraha, zákaz, příkaz, informace
PORADI = {k: i for i, k in enumerate(["P6", "P4", "P2", "A7", "B2", "B20a70", "B20a50", "B20a40", "B20a30", "B20a20", "B20a80", "C1", "C4a", "IZ5a", "IZ5b", "IZ8a", "IZ8b", "IP6", "IP2", "IP4b", "IP10a", "IP12"])}


def ulice():
    """Hrany sítě s vlastnostmi z nejbližší souběžné ulice OSM."""
    with open(WEB + "site.json", encoding="utf-8") as f:
        S = json.load(f)
    N, W, _ = geo.osm()
    G, tg = [], []
    for i, (n, t) in W.items():
        if t.get("highway") in ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "service", "motorway_link", "trunk_link", "primary_link",
                                "secondary_link", "tertiary_link"):
            p = geo.pts(N, W[i])
            if len(p) > 1:
                G.append(LineString(np.c_[p[:, 0], -p[:, 1]]))
                tg.append(t)
    st = STRtree(G)
    U = {}
    for i, e in enumerate(S["edges"]):
        if len(e[7]) < 2 or not (X0 + 12 < e[7][0][0] < X1 - 12 and Z0 + 12 < -e[7][0][1] < Z1 - 12):
            continue
        q = LineString([(p[0], -p[1]) for p in e[7]])
        b = [q.interpolate(f, normalized=True) for f in (.25, .5, .75)]
        k = Counter(int(st.query_nearest(c, max_distance=7, all_matches=False)[0]) if len(st.query_nearest(c, max_distance=7, all_matches=False)) else -1 for c in b).most_common(1)[0][0]
        U[i] = Ulice(i, e, tg[k] if k >= 0 else {})
    return S, U, N


def main():
    S, U, N = ulice()
    Z = Znacky()
    kol = Counter()
    uz = defaultdict(list)                               # uzel → [(ulice, směr jízdy DO uzlu)]
    for u in U.values():
        uz[u.a].append((u, -1))
        uz[u.b].append((u, 1))
    ven = lambda x, n: X0 + 8 < x < X1 - 8 and Z0 + 8 < -n < Z1 - 8
    B = lambda f: np.array([[x, -n] for x, n, t in N.values() if ven(x, n) and f(t)] or [[1e6, 1e6]], float)
    svet = cKDTree(np.r_[B(lambda t: t.get("highway") == "traffic_signals"), B(lambda t: "signal" in t.get("crossing", ""))])
    stop, dej = cKDTree(B(lambda t: t.get("highway") == "stop")), cKDTree(B(lambda t: t.get("highway") == "give_way"))
    smi = lambda u, smer: not u.ow or (smer > 0) == (u.ow > 0)   # jede se tudy tímto směrem?

    # 1) přechody
    osy = [(u, LineString(u.P)) for u in U.values() if not u.most]
    ot = STRtree([l for _, l in osy])
    for c, t, n, (a, b), l in vystup("prechody.pkl"):
        g = shapely.Point(c + n * (a + b) / 2)
        if svet.query([g.x, g.y])[0] < 14:
            continue                                     # u světel se značka přechodu nedává
        best = None
        for k in ot.query(g, predicate="dwithin", distance=max(5., (b - a) / 2)):
            u, L = osy[k]
            s = L.project(g)
            m = int(np.clip(round(s / max(u.L, 1e-6) * (len(u.s) - 1)), 0, len(u.s) - 1))
            if abs(float(u.t[m] @ np.asarray(t))) > .8 and u.tr > 0 and (best is None or L.distance(g) < best[2]):
                best = (u, s, L.distance(g), m)
        if not best:
            continue
        u, s, _, m = best
        for smer in (1, -1):
            if not smi(u, smer):
                continue
            q = (s if smer > 0 else u.L - s) - l / 2 - .7
            kol["IP6"] += Z.dej(u, max(q, 0), smer, ["IP6"], .5, posuny=(0, -1, -2, -3.5))
            if u.tr >= 3 and not u.ow:                   # dělicí ostrůvek: druhá značka vlevo
                p, tt, _, _ = u.bod(max(q, 0), smer)
                if Z.trida(*p) in OSTROV:
                    Z.o.append([*p, float(np.arctan2(-tt[0], -tt[1])), ["IP6"], 0])

    # 2) křižovatky: vedlejší dává přednost, hlavní má kosočtverec, kruhový objezd
    for n, K in uz.items():
        K = [(u, sm) for u, sm in K if u.tr > 0 and not u.most]
        if len(K) < 3:
            continue
        kruh = any(u.kruh for u, _ in K)
        M = max(u.tr for u, _ in K)
        for u, sm in K:
            if u.kruh or not smi(u, sm) or u.L < (4 if kruh else 14):
                continue
            s = u.L - max(q.w / 2 for q, _ in K if q is not u) - 2.2
            konec = u.P[-1] if sm > 0 else u.P[0]
            if kruh:
                s = max(u.L - 2.5, 1)
                kol["C1"] += Z.dej(u, s, sm, ["P4", "C1"], posuny=(0, -1, -2.5, -4, -6)) or Z.dej(u, s, sm, ["P4", "C1"], vlevo=True, posuny=(0, -1, -2.5, -4))
            elif M >= 3 and u.tr < M:
                st_ = stop.query(konec)[0] < 16
                kol["P6" if st_ else "P4"] += Z.dej(u, max(s, 1), sm, ["P6" if st_ else "P4"])
            elif M >= 3 and u.tr == M and min(q.tr for q, _ in K) < M and u.L > 30 and not (u.ow and u.tr >= 4):
                kol["P2"] += Z.dej(u, u.L - max(14., min(30., u.L / 3)), sm, ["P2"], .5)
    for k, q in enumerate(dej.data):                     # „dej přednost“ zapsané v mapě i na výjezdech z areálů
        if q[0] > 1e5 or any(np.hypot(o[0] - q[0], o[1] - q[1]) < 16 and set(o[3]) & {"P4", "P6"} for o in Z.o):
            continue
        g = shapely.Point(q)
        j = ot.query(g, predicate="dwithin", distance=3.)
        if not len(j):
            continue
        u, L = min((osy[i] for i in j), key=lambda v: v[1].distance(g))
        s = L.project(g)
        sm = 1 if s > u.L / 2 else -1
        if smi(u, sm):
            kol["P4"] += Z.dej(u, s if sm > 0 else u.L - s, sm, ["P4"])

    # 3) zóny: vjezd a konec zóny na jejím kraji
    for n, K in uz.items():
        K = [(u, sm) for u, sm in K if u.tr > 0 and not u.most]
        for u, sm in K:
            if u.zona and len(K) > 1 and any(q.zona < u.zona for q, _ in K if q is not u) and u.L > 12:
                s = max(q.w / 2 for q, _ in K if q is not u) + 4.5
                a, b = ("IZ5a", "IZ5b") if u.zona == 2 else ("IZ8a", "IZ8b")
                if smi(u, -sm):
                    kol[a] += Z.dej(u, min(s, u.L - 1), -sm, [a], .8)
                if smi(u, sm):
                    kol[b] += Z.dej(u, max(u.L - s, 1), sm, [b], .8)

    # 4) jednosměrky v sídlišti
    for u in U.values():
        if not u.ow or u.tr not in (1, 2) or u.kruh or u.most or u.L < 18:
            continue
        sm = 1 if u.ow > 0 else -1
        zac, kon = (u.a, u.b) if sm > 0 else (u.b, u.a)
        if any(not q.ow and q.tr > 0 for q, _ in uz[zac] if q is not u):
            kol["IP4b"] += Z.dej(u, 6., sm, ["IP4b"], .5)
        if any(not q.ow and q.tr > 0 for q, _ in uz[kon] if q is not u):
            kol["B2"] += Z.dej(u, u.L - 4., sm, ["B2"], vlevo=True, celem=-1)

    # 5) rychlost mimo zóny, když se mění
    for u in U.values():
        if u.tr < 3 or u.kruh or u.most or u.L < 45:
            continue
        for sm in (1, -1):
            if not smi(u, sm):
                continue
            _, t, _, _ = u.bod(0, sm)
            P = [q for q, k in uz[u.a if sm > 0 else u.b] if q is not u and smi(q, k) and q.tr >= 3 and float((q.t[-1 if k > 0 else 0] * k) @ t) > .5]
            if u.v in (20, 30, 40, 50, 70, 80) and (P and all(q.v != u.v for q in P)):
                kol["B20a"] += Z.dej(u, min(18., u.L / 3), sm, ["B20a%d" % u.v])

    # 6) slepé ulice: část sítě, ze které se nedá odjet jinudy
    for u in U.values():
        if u.tr not in (1, 2) or u.most or u.ow or u.L < 14:
            continue
        for n0, n1, sm in ((u.a, u.b, 1), (u.b, u.a, -1)):
            if sum(q.tr > 0 for q, _ in uz[n0]) < 3:
                continue
            videl, fr, L = {n1}, [n1], u.L
            while fr and len(videl) < 14 and n0 not in videl:
                for q, k in uz[fr.pop()]:
                    if q is u or q.tr == 0:
                        continue
                    m = q.a if k > 0 else q.b
                    if m not in videl:
                        videl.add(m)
                        fr.append(m)
                        L += q.L
            if n0 not in videl and len(videl) < 14 and L > 45 and not any(q.zona != u.zona for q, _ in uz[n1]):
                kol["IP10a"] += Z.dej(u, min(8., u.L - 1), sm, ["IP10a"], .5)

    # 7) zpomalovací prahy
    for x, n, t in N.values():
        if not ven(x, n) or t.get("traffic_calming") not in ("bump", "hump", "table", "cushion"):
            continue
        g = shapely.Point(x, -n)
        j = ot.query(g, predicate="dwithin", distance=3.)
        if not len(j):
            continue
        u, L = min((osy[i] for i in j), key=lambda v: v[1].distance(g))
        for sm in (1, -1):
            if smi(u, sm) and u.tr > 0:
                s = L.project(g)
                kol["IP2"] += Z.dej(u, max((s if sm > 0 else u.L - s) - 1.5, 0), sm, ["IP2"], .5)

    # 8) parkoviště: vjezd z ulice
    P = [p for k, _, p in vystup("plochy.pkl") if k == "parkoviste" and p.area > 250]
    pt = STRtree(P)
    mam = set()
    for n, K in uz.items():
        if not any(u.tr > 0 for u, _ in K):
            continue
        for u, sm in K:
            if u.tr or u.most or u.L < 12:
                continue
            j = pt.query(LineString(u.P), predicate="dwithin", distance=6.)
            j = [i for i in j if i not in mam]
            if j and smi(u, -sm):
                mam.update(j)
                kol["IP12"] += Z.dej(u, 5., -sm, ["IP12"], .5)

    # 9) přikázaný směr objíždění na čele dělicích ostrůvků (díry ve vozovce užší než šest metrů)
    V = shapely.union_all(np.array([p for k, _, p in vystup("plochy.pkl") if k == "vozovka"], object), grid_size=.01)
    for p in shapely.get_parts(V):
        for r in p.interiors:
            g = shapely.Polygon(r)
            c = np.asarray(r.coords)
            if not 3 < g.area < 320 or not ven(c[0, 0], -c[0, 1]):
                continue
            j = ot.query(g, predicate="dwithin", distance=7.)
            j = [i for i in j if osy[i][0].tr >= 2 and not osy[i][0].kruh]
            if not len(j):
                continue
            u, L = min((osy[i] for i in j), key=lambda v: (-v[0].tr, v[1].distance(g)))
            t = u.t[int(np.clip(round(L.project(g.centroid) / max(u.L, 1e-6) * (len(u.s) - 1)), 0, len(u.s) - 1))]
            f = c @ t
            if np.ptp(f) < 2.4 or np.ptp(c @ np.array([-t[1], t[0]])) > 6:
                continue
            for sm in (1, -1):
                if u.ow and sm != (1 if u.ow > 0 else -1):
                    continue
                k = f < f.min() + .5 if sm > 0 else f > f.max() - .5
                x = c[k].mean(0) + t * sm * .55
                if shapely.contains_xy(g, *x):
                    Z.o.append([*x, float(np.arctan2(-t[0] * sm, -t[1] * sm)), ["C4a"], 1])
                    kol["C4a"] += 1
    Z.sloucit()
    with open(WEB + "objekty.json", encoding="utf-8") as f:
        J = json.load(f)
    J["znacky"] = [[round(x, 2), round(-z, 2), round(a, 3), k, d] for x, z, a, k, d in Z.o]
    with open(WEB + "objekty.json", "w", encoding="utf-8") as f:
        json.dump(J, f, ensure_ascii=False, separators=(",", ":"))
    print("značek", sum(len(o[3]) for o in Z.o), "na sloupcích", len(Z.o), dict(kol), "bez místa", Z.nejde)


if __name__ == "__main__":
    sys.exit(main())
