"""Vlaky v Prokopském údolí a u Vltavy podle jízdního řádu PID: S6 přes Hlubočepy a Holyni, S65 po semmerinku přes Žvahov, S7 a rychlíky po hlavní trati.

Vstup data/gtfs (stejné dny jako tramvaje) a osy kolejí, které položila stavby.py (vlakove_osy.pkl). Výstup web/data/vlaky.json:
{cesty: [{x, n, y}], prejezdy: [[x, n, směr x, n, délka závory nebo 0, [[cesta, dráha], …]]], spoje: {prac: [[linka, cesta, typ, cíl, [příjezd, odjezd, dráha, …]]], so, ne}}; čas v sekundách od půlnoci, dráha středu vlaku
v metrech od začátku cesty. Do seznamu patří zastávky v oblasti a po jedné před ní a za ní; body, kde vlak jen projíždí, se vynechávají.
"""
import collections
import csv
import datetime
import json
import os
import sys

import numpy as np
import shapely
from pyproj import Transformer
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

from spolecne import DATA, X0, X1, Z0, Z1, vystup

W = "/home/claude/barrandov/web/data/"
DNY = dict(prac=datetime.date(2026, 12, 22), so=datetime.date(2027, 1, 2), ne=datetime.date(2027, 1, 3))
G = DATA + "gtfs/"
TYP = {"S6": "motor", "S65": "motor", "S7": "patro", "R16": "souprava", "R26": "souprava"}         # nostalgické spoje T se vynechávají


def cti(f):
    return csv.DictReader(open(G + f, encoding="utf-8-sig"))


def jezdi():
    """Funkce (služba, den) → jede?"""
    kal = {c["service_id"]: c for c in cti("calendar.txt")}
    vyj = collections.defaultdict(dict)
    for c in cti("calendar_dates.txt"):
        vyj[c["service_id"]][c["date"]] = c["exception_type"]
    dny = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")

    def f(s, d):
        k = d.strftime("%Y%m%d")
        if k in vyj.get(s, {}):
            return vyj[s][k] == "1"
        c = kal.get(s)
        return bool(c and c["start_date"] <= k <= c["end_date"] and c[dny[d.weekday()]] == "1")
    return f


def sek(t):
    h, m, s = map(int, t.split(":"))
    return h * 3600 + m * 60 + s


def tvary(ids):
    T = Transformer.from_crs(4326, 32633, always_xy=True)
    o = collections.defaultdict(list)
    with open(G + "shapes.txt", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["shape_id"] in ids:
                o[r["shape_id"]].append((int(r["shape_pt_sequence"]), float(r["shape_pt_lon"]), float(r["shape_pt_lat"]), float(r["shape_dist_traveled"] or 0)))
    v = {}
    for k, L in o.items():
        L.sort()
        x, y = T.transform([q[1] for q in L], [q[2] for q in L])
        v[k] = np.c_[np.array(x) - 455400, -(np.array(y) - 5542500), [q[3] for q in L]]
    return v


def na_koleje(P, osy):
    """Posadí trasu na položené koleje: v každém bodě nejbližší osa, při souběhu ta vpravo ve směru jízdy, bez přeskakování mezi kolejemi."""
    d = np.gradient(P, axis=0)
    d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]
    n = np.c_[-d[:, 1], d[:, 0]]
    K = np.concatenate([q for q, _ in osy])
    Y = np.concatenate([y for _, y in osy])
    kdo = np.concatenate([np.full(len(q), i) for i, (q, _) in enumerate(osy)])
    t = cKDTree(K)
    kand = t.query_ball_point(P + n * 1.6, 9.)
    cena, zpet, vol = [], [], []
    for i, L in enumerate(kand):                            # dynamické programování: vzdálenost od pravé koleje + cena za přeskok
        L = np.array(L, int)
        if len(L):
            u = [L[kdo[L] == k][np.argmin(np.hypot(*(K[L[kdo[L] == k]] - P[i]).T))] for k in np.unique(kdo[L])]
        else:
            u = [-1]
        c = np.array([25. if q < 0 else np.hypot(*(K[q] - P[i] - n[i] * 1.6)) for q in u])
        if i:
            M = np.array([[(0 if q >= 0 and r >= 0 and kdo[q] == kdo[r] else 3. if q >= 0 and r >= 0 and np.hypot(*(K[q] - K[r])) < 6.5 else 12.) for r in vol[-1]] for q in u])
            S = M + cena[-1]
            zpet.append(S.argmin(1))
            c = c + S.min(1)
        vol.append(u)
        cena.append(c)
    j = int(np.argmin(cena[-1]))
    o = [vol[-1][j]]
    for i in range(len(vol) - 1, 0, -1):
        j = int(zpet[i - 1][j])
        o.append(vol[i - 1][j])
    o = np.array(o[::-1])
    ok = o >= 0
    Q = np.where(ok[:, None], K[o], np.nan)
    return Q, np.where(ok, Y[o], np.nan)


def prejezdy(cesty):
    """Výstražníky a závory u úrovňových přejezdů z mapy: vždy vpravo před kolejí, čelem k přijíždějícímu; šířka ulice ze zaměřených ploch."""
    sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"), "/home/claude/barrandov/gen"]
    from zdroje import Zdroje
    q = Zdroje().osm
    voz = [p for d, _, p in vystup("plochy.pkl") if d in ("vozovka", "parkoviste")]
    tv = shapely.STRtree(voz)
    ulice = [(g, t) for g, t in zip(q["cesty"], q["c_vl"]) if t.get("highway") in ("living_street", "residential", "tertiary", "secondary", "service", "unclassified")]
    tr = [np.c_[c["x"], -np.array(c["n"])] for c in cesty]
    st = [np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))] for P in tr]
    out = []
    for x, z, t in q["body"]:
        if t.get("railway") != "level_crossing" or t.get("crossing:light") != "yes" or not (X0 + 8 < x < X1 - 8 and Z0 + 8 < z < Z1 - 8):
            continue
        b = np.array([x, z])
        kol = [(i, j) for i, P in enumerate(tr) for j in [int(np.argmin(np.hypot(*(P - b).T)))] if np.hypot(*(P[j] - b)) < 7]
        g = min((u for u, _ in ulice), key=lambda u: u.distance(shapely.Point(x, z)))
        if not kol or g.distance(shapely.Point(x, z)) > 1:
            print("přejezd", t.get("ref"), "bez koleje nebo bez ulice")
            continue
        s0 = g.project(shapely.Point(x, z))
        for o in (1, -1):                                    # o = směr příjezdu podél čáry ulice
            for u in np.arange(3., 16., .4):                 # místo, odkud je k ose nejbližší koleje 4,6 m
                a = np.array(g.interpolate(np.clip(s0 - o * u, 0, g.length)).coords[0])
                if min(np.hypot(*(tr[i] - a).T).min() for i, _ in kol) >= 4.6:
                    break
            e = np.array(g.interpolate(np.clip(s0 - o * (u - 2), 0, g.length)).coords[0]) - a
            e = e if np.hypot(*e) > .3 else b - a
            e /= np.hypot(*e)
            r = np.array([-e[1], e[0]])
            pr = shapely.LineString([a - r * 7, a + r * 7])
            k = shapely.union_all([shapely.intersection(voz[j], pr) for j in tv.query(pr, predicate="intersects")])
            k = [shapely.get_coordinates(v) for v in shapely.get_parts(k) if v.distance(shapely.Point(a)) < .6]
            w = [float((c - a) @ r) for v in k for c in v] or [-2.6, 2.6]
            hi, lo = np.clip(max(w), 1.4, 3.6), np.clip(min(w), -3.6, -1.4)
            m = a + r * (hi + .75)
            zav = {"full": hi - lo + .6, "half": (hi - lo) / 2 + .7}.get(t.get("crossing:barrier"), 0)
            out.append([round(float(v), 2) for v in (m[0], -m[1], e[0], -e[1], zav)] + [[[i, round(float(st[i][j]), 1)] for i, j in kol]])
        print("přejezd", t.get("ref"), g.length and round(float(hi - lo), 1), "m široký, závory", t.get("crossing:barrier"))
    return out


def main():
    linky = {r["route_id"]: r["route_short_name"] for r in cti("routes.txt") if r["route_type"] == "2" and r["route_short_name"] in TYP}
    spoje = {t["trip_id"]: t for t in cti("trips.txt") if t["route_id"] in linky}
    f = jezdi()
    spoje = {k: t for k, t in spoje.items() if any(f(t["service_id"], d) for d in DNY.values())}
    st = collections.defaultdict(list)
    with open(G + "stop_times.txt", encoding="utf-8-sig") as q:
        for r in csv.DictReader(q):
            if r["trip_id"] in spoje:
                st[r["trip_id"]].append((int(r["stop_sequence"]), sek(r["arrival_time"]), sek(r["departure_time"]), float(r["shape_dist_traveled"] or 0),
                                         r["stop_id"], r["pickup_type"] == "1" and r["drop_off_type"] == "1"))
    jmena = {q["stop_id"]: q["stop_name"].replace("Praha-", "") for q in cti("stops.txt")}
    tv = tvary({t["shape_id"] for t in spoje.values()})
    osy = vystup("vlakove_osy.pkl")
    cesty, klic, cil, J = [], {}, {}, {d: [] for d in DNY}
    v = [X0 + 6, X1 - 6, Z0 + 6, Z1 - 6]
    for k, t in spoje.items():
        L = sorted(st[k])
        L = [q for i, q in enumerate(L) if i in (0, len(L) - 1) or not q[5]]
        S = tv.get(t["shape_id"])
        if S is None or len(L) < 2:
            continue
        uv = (S[:, 0] > v[0]) & (S[:, 0] < v[1]) & (S[:, 1] > v[2]) & (S[:, 1] < v[3])
        if not uv.any():
            continue
        s = S[:, 2] * (1000. if S[-1, 2] < 400 else 1.)
        g = np.arange(s[max(0, np.flatnonzero(uv)[0] - 1)], s[min(len(s) - 1, np.flatnonzero(uv)[-1] + 1)], 4.)
        P = np.c_[np.interp(g, s, S[:, 0]), np.interp(g, s, S[:, 1])]
        u = (P[:, 0] > v[0]) & (P[:, 0] < v[1]) & (P[:, 1] > v[2]) & (P[:, 1] < v[3])
        a, b = np.flatnonzero(u)[[0, -1]]
        g, P = g[a:b + 1], P[a:b + 1]
        if len(P) < 60:
            continue
        w = (linky[t["route_id"]] in ("S6", "S65"), int(P[0, 0] // 60), int(P[0, 1] // 60), int(P[-1, 0] // 60), int(P[-1, 1] // 60))
        if w not in klic:
            Q, y = na_koleje(P, osy)
            m = np.isfinite(y)
            if m.mean() < .85:
                klic[w] = None
                print("trasa", linky[t["route_id"]], P[0].round(), P[-1].round(), "bez kolejí na", round(100 * (1 - m.mean())), "%")
            else:
                i = np.arange(len(P))
                Q = np.c_[[np.interp(i, i[m], Q[m, c]) for c in (0, 1)]].T
                y = np.interp(i, i[m], y[m])
                Q = np.c_[gaussian_filter1d(Q[:, 0], 2.2, mode="nearest"), gaussian_filter1d(Q[:, 1], 2.2, mode="nearest")]
                klic[w] = len(cesty)
                cesty.append(dict(x=Q[:, 0].round(2).tolist(), n=(-Q[:, 1]).round(2).tolist(), y=gaussian_filter1d(y, 2.2, mode="nearest").round(2).tolist()))
                print("trasa", len(cesty) - 1, linky[t["route_id"]], P[0].round(), P[-1].round(), "%.0f m" % (g[-1] - g[0]), "na kolejích %.0f %%" % (100 * m.mean()))
        c = klic[w]
        if c is None:
            continue
        d = np.array([q[3] for q in L]) * (1000. if S[-1, 2] < 400 else 1.) - g[0]
        i0 = max(0, int(np.searchsorted(d, 0)) - 1)          # poslední zastávka před oblastí a první za ní
        i1 = min(len(d), int(np.searchsorted(d, g[-1] - g[0])) + 1)
        o = [round(float(v)) for q, e in zip(L[i0:i1], d[i0:i1]) for v in (q[1], q[2], e)]
        if len(o) < 6:
            continue
        for den, datum in DNY.items():
            if f(t["service_id"], datum):
                J[den].append([linky[t["route_id"]], c, TYP[linky[t["route_id"]]], cil.setdefault(jmena[L[-1][4]], len(cil)), o])
    for den in J:
        J[den].sort(key=lambda q: q[4][0])
    json.dump(dict(cesty=cesty, cile=list(cil), prejezdy=prejezdy(cesty), spoje=J), open(W + "vlaky.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("vlaků", {k: len(q) for k, q in J.items()}, "cest", len(cesty), collections.Counter(q[0] for q in J["prac"]))


if __name__ == "__main__":
    sys.exit(main())
