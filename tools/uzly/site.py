"""Síť chodců přes víceúrovňová místa: podchody jako nové hrany, výšky podél lávek a mostů.

site0.json (gen/net.py) → web/data/site.json; hrana chodníku [od, do, druh, body, půl šířky, výšky?].
"""
import collections
import json
import os
import pickle
import shutil

import numpy as np

import chuze
import jizdni
import mostni
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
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


def okraje(edges, G, D):
    """Ke každému bodu osy ulice kraje skutečné vozovky: vzdálenost levého (−) a pravého (+) okraje podél kolmice.

    Osa z mapy bývá o metr dva mimo střed a šířka jen odhad; pruhy se proto počítají z těchto dvou čísel (traffic.js lane)."""
    jede = [G[np.array([d in v for d in D])] for v in (("vozovka", "parkoviste"), ("vozovka", "parkoviste", "zpevnena"))]
    stromy = [STRtree(g) for g in jede]
    n = 0
    for e in edges:
        U, t = jede[e[2] < 2], stromy[e[2] < 2]           # účelová cesta smí vést i po betonu a dlažbě
        P = np.array([[x, -z] for x, z, *_ in e[7]], float)
        if e[10] or len(P) < 2 or not ((P[:, 0] > X0 + 12) & (P[:, 0] < X1 - 12) & (P[:, 1] > Z0 + 12) & (P[:, 1] < Z1 - 12)).all():
            continue
        d = np.gradient(P, axis=0)
        d /= np.maximum(np.hypot(*d.T)[:, None], 1e-9)
        m = np.c_[-d[:, 1], d[:, 0]]                     # vpravo od směru jízdy
        dosah = max(e[11] / 2 + 3.5, 6.)
        R = []
        for p, v in zip(P, m):
            l = LineString([p - v * dosah, p + v * dosah])
            j = t.query(l, predicate="intersects")
            I = []
            for g in shapely.get_parts(shapely.intersection(shapely.union_all(U[j]), l)) if len(j) else ():
                if g.geom_type == "LineString" and g.length > 2.2:
                    u = (shapely.get_coordinates(g) - p) @ v
                    I.append((float(u.min()), float(u.max())))
            I = [i for i in I if i[0] < 2.5 and i[1] > -2.5]
            R.append(min(I, key=lambda i: 0 if i[0] <= 0 <= i[1] else min(abs(i[0]), abs(i[1]))) if I else None)
        ok = [i for i, r in enumerate(R) if r is not None]
        if len(ok) < max(2, .5 * len(R)):
            continue
        a, b = (np.interp(np.arange(len(R)), ok, [R[i][k] for i in ok]) for k in (0, 1))
        w = e[11]
        # křižovatky, zálivy a plochy bez okraje: šířka nejvýš o 1,2 m na každou stranu větší než obvyklá
        sa, sb = np.median(a), np.median(b)
        a, b = np.maximum(a, min(sa, -w / 2 + .4) - 1.2 if sa > -dosah + .3 else -w / 2), np.minimum(b, max(sb, w / 2 - .4) + 1.2 if sb < dosah - .3 else w / 2)
        if len(a) > 4:
            a, b = (np.r_[q[0], [np.median(q[max(0, i - 1):i + 2]) for i in range(1, len(q) - 1)], q[-1]] for q in (a, b))
            a[[0, -1]], b[[0, -1]] = a[[1, -2]], b[[1, -2]]
        for q, u, v in zip(e[7], a, b):
            del q[3:]
            q += [round(float(u), 1), round(float(v), 1)]
        n += 1
    return n


PESKY = {"footway", "path", "steps", "pedestrian", "cycleway", "living_street", "residential", "service", "track", "unclassified", "platform"}


def rozsir(S, vychod=1240.):
    """Síť chodců z první verze končila na hranici sídliště; tady dostane i údolí, háj, Holyni a Hlubočepy (značené trasy, pěšiny, ulice)."""
    import geo
    import osmras
    N, W_, _ = geo.osm()
    uzel = {(p[0], p[1]): i for i, p in enumerate(S["pn"])}
    st = STRtree([LineString(e[3]) if len(e[3]) > 1 else shapely.Point(e[3][0]) for e in S["pe"]])
    use, L = collections.Counter(), []
    for n, t in W_.values():
        if t.get("highway") not in PESKY or t.get("foot") == "no" or t.get("indoor") == "yes" or t.get("tunnel") == "yes" or t.get("access") in ("private", "no") and t.get("foot") not in ("yes", "designated", "permissive"):
            continue
        q = [k for k in n if k in N and X0 + 8 < N[k][0] < vychod and Z0 + 8 < -N[k][1] < Z1 - 8]
        if len(q) < 2 or len(q) < len([k for k in n if k in N]) * .5:
            continue
        L.append((t, q))
        use.update(q)
        use.update([q[0], q[-1]])
    nove = []
    for t, q in L:
        rez = [0] + [a for a in range(1, len(q) - 1) if use[q[a]] > 1] + [len(q) - 1]
        d = 3 if t.get("footway") == "crossing" else {"steps": 1, "residential": 2, "living_street": 2, "service": 2, "unclassified": 2}.get(t["highway"], 0)
        for a, b in zip(rez[:-1], rez[1:]):
            g = [[round(float(N[k][0]), 1), round(float(N[k][1]), 1)] for k in q[a:b + 1]]
            if len(g) < 2 or LineString(g).length < .3:
                continue
            m = LineString(g).interpolate(.5, normalized=True)
            if len(st.query(m, predicate="dwithin", distance=.35)):
                continue
            r = []
            for k, c in ((q[a], g[0]), (q[b], g[-1])):
                c = tuple(c)
                if c not in uzel:
                    uzel[c] = len(S["pn"])
                    S["pn"].append([c[0], c[1], 1 if N[k][2].get("highway") == "crossing" else 0])
                r.append(uzel[c])
            nove.append([r[0], r[1], d, g, round(osmras.width(t) / 2, 1)])
    pe = S["pe"] + nove
    n = len(S["pn"])
    A = coo_matrix((np.ones(len(pe)), ([e[0] for e in pe], [e[1] for e in pe])), shape=(n, n))
    _, k = connected_components(A, directed=False)
    hl = collections.Counter(k[e[0]] for e in S["pe"]).most_common(1)[0][0]
    S["pe"] = [e for e in pe if k[e[0]] == hl]
    print("síť chodců: hran", len(pe) - len(nove), "+", len(S["pe"]) - len(pe) + len(nove), "km %.1f" % (sum(LineString(e[3]).length for e in S["pe"]) / 1000))


def mimo_koleje(S):
    """Cesty vedené v ose koleje nebo těsně podél ní (v mapě nepřesný zákres): nikdo nechodí třicet metrů po trati."""
    from stavby_zaklad import Trat
    o = Trat().o
    t = cKDTree(np.concatenate([o[k]["P"] for k in "AB"]))
    zle = set()
    for i, e in enumerate(S["pe"]):
        l = LineString([(x, -n) for x, n, *_ in e[3]]) if len(e[3]) > 1 else None
        if l is None or l.length < 25:
            continue
        q = shapely.get_coordinates(shapely.line_interpolate_point(l, np.arange(0, l.length, 1.)))
        if (t.query(q)[0] < 2.9).mean() > .5:
            zle.add(i)
    pe = [e for i, e in enumerate(S["pe"]) if i not in zle]
    n = len(S["pn"])
    k = connected_components(coo_matrix((np.ones(len(pe)), ([e[0] for e in pe], [e[1] for e in pe])), shape=(n, n)), directed=False)[1]
    hl = collections.Counter(k[e[0]] for e in pe).most_common(1)[0][0]
    S["pe"] = [e for e in pe if k[e[0]] == hl]
    return len(zle)


def main():
    if not os.path.exists(OUT + "site0.json"):
        shutil.copy(W + "site.json", OUT + "site0.json")
    S = json.load(open(OUT + "site0.json", encoding="utf-8"))
    R = pickle.load(open(UZLY + "reseni.pkl", "rb"))
    Z = Zdroje()
    rozsir(S)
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
    M = [m for m in R["mosty"] if not m["oblast"].is_empty or 1200000 <= m["id"] < 1300000]      # i nízké můstky přes potok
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
    print("os srovnaných s povrchem", jizdni.do_site(S, P))
    t, vyr = STRtree(G), 0
    for e in S["edges"]:
        q = np.array([[x, -z] for x, z, *_ in e[7]])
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
    print("ulic s okraji podle skutečné vozovky", okraje(S["edges"], G, [q[0] for q in P]), "z", len(S["edges"]))
    print("cesty se vyhnou překážkám na", obejdi(S["pe"], prekazky(), G, [q[0] for q in P]), "místech")
    print("cest podél koleje vyřazeno", mimo_koleje(S))
    n, zb = chuze.oprav(S, P, prekazky())
    print("cest přetrasovaných mimo hrany zdí", n, "bez schůdné trasy", zb)
    json.dump(S, open(W + "site.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("hran podchodů", novych, "hran s výškou mostu", vysek)


if __name__ == "__main__":
    main()
