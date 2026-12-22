"""Síť chodců přes víceúrovňová místa: podchody jako nové hrany, výšky podél lávek a mostů.

site0.json (gen/net.py) → web/data/site.json; hrana chodníku [od, do, druh, body, půl šířky, výšky?].
"""
import json
import os
import pickle
import shutil

import numpy as np

import mostni
import shapely
from scipy.spatial import cKDTree
from shapely import LineString, STRtree, line_interpolate_point
from spolecne import vystup
from zdroje import OUT, UZLY, X0, X1, Z0, Z1, Zdroje, uroven

JEZDI = ("vozovka", "parkoviste", "zpevnena", "trat", "zeleznice", "stavba", "dum")    # chodník jen na šířku vjezdu, viz PRES
PRES = 13.                                               # nejdelší souvislý úsek po chodníku nebo trávě, který je ještě vjezd

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")


def prekazky():
    """Kmeny, lampy, skříně a mobiliář: body (x, z), kterým se osa cesty vyhne."""
    d = np.fromfile(W + "stromy.bin", np.dtype([("x", "<i2"), ("n", "<i2"), ("q", "V4")]))
    O = json.load(open(W + "objekty.json", encoding="utf-8"))
    P = [np.c_[d["x"] / 10., -d["n"] / 10.]]
    for k in ("lampy", "skrine", "lavicky", "kose", "trideny", "stozary"):
        if O.get(k):
            P.append(np.array([[o[0], -o[1]] for o in O[k]], float))
    return np.concatenate(P)


def obejdi(pe, P, G, D, vule=.85):
    """Osa cesty se překážce vyhne obloukem dlouhým 2,6 m na tu stranu, kde je zpevněná plocha a blíž původní ose."""
    t = cKDTree(P)
    T = STRtree(G)
    n = 0
    for e in pe:
        if e[2] == 2 or len(e) > 5 or len(e[3]) < 2:
            continue
        l = LineString([(x, -z) for x, z in e[3]])
        if l.length < 3.2:
            continue
        s = np.arange(0, l.length + .4, .4)
        q = np.array([l.interpolate(min(v, l.length)).coords[0] for v in s])
        kand = {k for r in t.query_ball_point(q, vule + .25) for k in r}
        posun = {}
        for k in kand:
            u = l.project(shapely.Point(P[k]))
            if not 1.3 < u < l.length - 1.3:
                continue
            c = np.asarray(l.interpolate(u).coords[0])
            d = np.hypot(*(c - P[k]))
            if d >= vule:
                continue
            a, b = np.asarray(l.interpolate(u - .4).coords[0]), np.asarray(l.interpolate(u + .4).coords[0])
            m = np.array([-(b - a)[1], (b - a)[0]]) / max(np.hypot(*(b - a)), 1e-9)
            volby = []
            for z in (1, -1):
                w = P[k] + m * z * vule
                j = T.query(shapely.Point(w), predicate="within")
                dr = D[j[0]] if len(j) else "mimo"
                volby.append((np.hypot(*(w - c)) + (4 if dr in ("dum", "trat", "voda") else 1.2 if dr == "vozovka" else 0 if dr in ("chodnik", "zpevnena", "mlat", "schody") else .5), tuple(w)))
            posun[u] = min(volby)[1]
        if not posun:
            continue
        body = [(l.project(shapely.Point((x, -z))), (x, -z)) for x, z in e[3]]
        body = [b for i, b in enumerate(body) if i in (0, len(body) - 1) or all(abs(b[0] - u) > 1.3 for u in posun)]
        for u, w in posun.items():
            body.append((u, w))
            for v in (u - 1.3, u + 1.3):
                if all(abs(v - x) > 1.2 for x in posun if x != u):
                    body.append((v, l.interpolate(v).coords[0]))
        body.sort(key=lambda b: b[0])
        e[3] = [[round(float(x), 1), round(float(-z), 1)] for _, (x, z) in body]
        n += len(posun)
    return n


def main():
    if not os.path.exists(OUT + "site0.json"):
        shutil.copy(W + "site.json", OUT + "site0.json")
    S = json.load(open(OUT + "site0.json", encoding="utf-8"))
    R = pickle.load(open(UZLY + "reseni.pkl", "rb"))
    Z = Zdroje()
    pn = np.array([[p[0], -p[1]] for p in S["pn"]])
    novych = vysek = 0
    for p in R["podchody"]:
        if p["auto"]:
            continue
        c = np.array(p["osa"].coords)
        a, b = (int(np.argmin(np.hypot(*(pn - q).T))) for q in (c[0], c[-1]))
        if a == b or np.hypot(*(pn[a] - c[0])) > 1.5 or np.hypot(*(pn[b] - c[-1])) > 1.5:
            continue
        K = p["konce"]
        B = [np.asarray(k["bod"], float) for k in K]
        body = [pn[a], B[0], B[1], pn[b]]
        Y = [K[0]["y"] + .12, K[0]["y"] + .13, K[1]["y"] + .13, K[1]["y"] + .12]
        S["pe"].append([a, b, 0, [[round(float(x), 1), round(float(-z), 1)] for x, z in body], round(p["w"] / 2 - .5, 1), [round(float(y), 2) for y in Y]])
        novych += 1
    M = [m for m in R["mosty"] if not m["oblast"].is_empty]
    for m in M:                                          # hrany po mostě: výška mostovky
        C = Z.cesty(m["obrys"], lambda t: uroven(t) > 0 and t.get("highway") in ("footway", "path", "pedestrian", "cycleway", "steps"))
        if not C:
            continue
        V = np.concatenate([np.round(np.array(l.coords), 1) for l, _ in C])
        for e in S["pe"]:
            q = np.array([[x, -n] for x, n in e[3]])
            if len(e) > 5 or not np.all([np.hypot(*(V - w).T).min() < .16 for w in q]):
                continue
            hi = m["vyska"].rozsah(q[:, 0], q[:, 1])[1]
            na = np.array([m["obrys"].buffer(1.2).contains(mostni.shapely.Point(w)) for w in q])
            if not na.any():
                continue
            e.append([round(float(h if n else t + .12), 2) for h, n, t in zip(hi, na, Z.vyska(q[:, 0], q[:, 1]))])
            vysek += 1
    # auta: hrany, které nevedou po vozovce (vnitřky garáží, pěšiny v zahradách), se z provozu vyřadí
    P = vystup("plochy.pkl")
    G = np.array([p[2] for p in P], object)
    t, vyr = STRtree(G), 0
    for e in S["edges"]:
        q = np.array([[x, -z] for x, z, _ in e[7]])
        if e[10] or not ((q[:, 0] > X0 + 5) & (q[:, 0] < X1 - 5) & (q[:, 1] > Z0 + 5) & (q[:, 1] < Z1 - 5)).all():
            continue
        L = LineString(q)
        c = line_interpolate_point(L, np.arange(1.5, max(L.length - 1.5, 1.6), 2.))
        i, j = t.query(c, predicate="intersects")
        jede = np.zeros(len(c), bool)
        jede[i[[P[k][0] in JEZDI for k in j]]] = True
        beh = nej = 0
        for v in jede:
            beh = 0 if v else beh + 2
            nej = max(nej, beh)
        if len(c) > 3 and e[2] < 3 and (jede.mean() < .45 or nej > PRES):
            e.append(1)
            vyr += 1
    print("vyřazeno hran mimo vozovku", vyr)
    print("cesty se vyhnou překážkám na", obejdi(S["pe"], prekazky(), G, [q[0] for q in P]), "místech")
    json.dump(S, open(W + "site.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("hran podchodů", novych, "hran s výškou mostu", vysek)


if __name__ == "__main__":
    main()
