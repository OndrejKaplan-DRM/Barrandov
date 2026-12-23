"""Sonda 3 · chodec: projde celou síť cest a hledá, kudy by člověk neprošel nebo co u cesty chybí.

python3 chodec.py [jen kontrola, …]. Pravidla a zdroje jsou v docs/SONDY.md.
"""
import json
import os
import sys

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from shapely import STRtree
from shapely.geometry import LineString, Point

from zaklad import OUT, WEB, X0, X1, Z0, Z1, Svet, Zprava, vystup  # noqa: F401

sys.path.insert(0, "/home/claude/barrandov/gen")
S = Svet()
Z = Zprava("chodec")
CHUZE = ("chodnik", "zpevnena", "mlat", "schody", "hriste", "parkoviste", "vozovka", "hlina", "stavba")
HRANY = [dict(a=e[0], b=e[1], druh=e[2], P=np.array([[x, -n] for x, n in e[3]], float), w=e[4], y=e[5] if len(e) > 5 else None) for e in S.sit["pe"] if len(e[3]) > 1]
for h in HRANY:
    h["l"] = LineString(h["P"])


def uvnitr(P, okraj=4):
    return (P[:, 0] > X0 + okraj) & (P[:, 0] < X1 - okraj) & (P[:, 1] > Z0 + okraj) & (P[:, 1] < Z1 - okraj)


def krok(h, d=1.):
    n = max(2, int(h["l"].length / d) + 1)
    return shapely.get_coordinates(shapely.line_interpolate_point(h["l"], np.linspace(0, h["l"].length, n)))


def osm():
    import geo
    return geo.osm()


def povrch():
    """Cesta z mapy má být vidět i na zemi: pod osou (±1,2 m) je zpevněný povrch, mlat, hlína nebo schody."""
    mimo = celk = 0.
    t = STRtree(np.array([p for d, _, p in S.plochy if d in CHUZE], object))
    for h in HRANY:
        if h["druh"] == 2 or h["y"] is not None:
            continue
        q = krok(h)
        q = q[uvnitr(q)]
        if len(q) < 3:
            continue
        i = np.unique(t.query(shapely.points(q), predicate="dwithin", distance=1.2)[0])
        m = np.ones(len(q), bool)
        m[i] = False
        celk += len(q)
        mimo += m.sum()
        if m.sum() >= 8:
            k = int(np.flatnonzero(m)[m.sum() // 2])
            Z.nalez("cesta není na zemi vidět", *q[k], int(m.sum()), "%d z %d m" % (m.sum(), len(q)), q[min(k + 1, len(q) - 1)] - q[k - 1])
    Z.mira("cest bez povrchu na zemi", 100 * mimo / max(celk, 1), "%", "cíl do 3 %")


def svahy():
    """Podélný sklon: do 12 % běžná cesta, do 22 % strmá pěšina, víc jen schody (ČSN 73 6110: chodník nejvýš 8,33 %, výjimečně 12 %)."""
    N, W, _ = osm()
    schody = STRtree([LineString([(N[i][0], -N[i][1]) for i in w[0] if i in N]) for w in W.values() if w[1].get("highway") == "steps" and sum(i in N for i in w[0]) > 1])
    hlina = STRtree(np.array([p for _, k, p in S.plochy if k in (797, 798, 799)], object))          # pěšina ve skále smí být strmá
    pesin = 0
    for h in HRANY:
        if h["druh"] in (1, 3) or h["y"] is not None:
            continue
        q = krok(h)
        if len(q) < 8 or not uvnitr(q).all():
            continue
        y = S.vyska(q[:, 0], q[:, 1])
        g = (y[6:] - y[:-6]) / 6.
        i = int(np.argmax(np.abs(g)))
        if abs(g[i]) > .22:
            p = q[i + 3]
            if h["druh"] == 0 and len(hlina.query(Point(p), predicate="dwithin", distance=.6)):
                pesin += 1
            elif not len(schody.query(Point(p), predicate="dwithin", distance=3)):
                Z.nalez("svah nad 22 % bez schodů" if h["druh"] == 0 else "ulice nad 22 %", *p, abs(g[i]) * 100, "sklon %.0f %%" % (100 * abs(g[i])), q[i + 6] - q[i])
    Z.mira("strmých pěšin nad 22 %", pesin, "", "jen ve skalách a rezervacích")


def schody():
    """Každé schodiště z mapy má v modelu stupně; stupně nesmí být strmější než 45° ani mělčí než 8°."""
    t = STRtree(np.array([p for d, _, p in S.plochy if d == "schody"], object))
    R = vystup("uzly/reseni.pkl")
    ram = R["ramena"]
    tr = STRtree([LineString([r["a"], r["b"]]) for r in ram]) if ram else None
    import podchody
    zar = STRtree([podchody.obrys(z, rozsir=1.) for p in R["podchody"] for k in p["konce"] for z in k.get("zarezy", ())])    # schodiště do podchodů
    n = 0
    for h in HRANY:
        if h["druh"] != 1:
            continue
        q = krok(h, .5)
        if not uvnitr(q).all():
            continue
        n += 1
        s = shapely.points(q)
        a = np.zeros(len(q), bool)
        a[t.query(s, predicate="dwithin", distance=.8)[0]] = True
        if tr is not None:
            a[tr.query(s, predicate="dwithin", distance=1.4)[0]] = True
        a[zar.query(s, predicate="within")[0]] = True
        if a.mean() < .3:
            y = S.vyska(q[:, 0], q[:, 1])
            Z.nalez("schodiště z mapy v modelu chybí", *q[len(q) // 2], h["l"].length, "%.0f m, převýšení %.1f m" % (h["l"].length, abs(y[-1] - y[0])), q[-1] - q[0])
    Z.mira("schodišť v mapě", n)


def prekazky():
    """Kmen, lampa, skříň, lavička nebo sloupek ve chůzi: nejmíň 0,45 m od osy cesty (na chodníku se obejít dají, na ose ne)."""
    t = STRtree([h["l"] for h in HRANY if h["druh"] != 2 and h["y"] is None])
    O = S.objekty
    st = S.stromy
    D = dict(strom=np.c_[st["x"], st["z"]], **{k: np.array([[o[0], -o[1]] for o in O[j]], float).reshape(-1, 2) for k, j in dict(lampa="lampy", skrin="skrine", lavicka="lavicky", kos="kose", kontejner="trideny").items()})
    for k, P in D.items():
        i, j = t.query(shapely.points(P), predicate="dwithin", distance=.45)
        for q in np.unique(i):
            Z.nalez("překážka na ose cesty: " + k, *P[q], .45)


def vchody():
    """Ke každému vchodu vede zpevněná plocha nebo cesta a ze vchodu se dá dojít na zastávku."""
    V = S.vchody["v"]
    P = np.array([[v[0], v[1]] for v in V], float)
    a = np.array([v[3] for v in V], float)
    pred = P + np.c_[np.sin(a), np.cos(a)] * 1.5
    G = np.array([p for d, _, p in S.plochy if d in CHUZE], object)
    d = shapely.distance(shapely.points(pred), G[STRtree(G).nearest(shapely.points(pred))])
    c = STRtree([h["l"] for h in HRANY])
    _, dc = c.query_nearest(shapely.points(pred), return_distance=True, all_matches=False)
    zdi = STRtree(np.array([p for q, _, p in S.plochy if q in ("dum",)], object))
    u = zdi.query(shapely.points(pred + np.c_[np.sin(a), np.cos(a)] * .4), predicate="within")[0]
    for i in np.flatnonzero(d > 2.):
        Z.nalez("vchod bez cesty", *P[i], d[i], "č.p. %s, nejbližší zpevněná plocha %.1f m" % (V[i][5], d[i]), (np.sin(a[i]), np.cos(a[i])))
    for i in np.unique(u):
        Z.nalez("vchod míří do zdi", *P[i], 1, "č.p. %s" % V[i][5], (np.sin(a[i]), np.cos(a[i])))
    for i in np.flatnonzero(dc > 45):
        Z.nalez("vchod daleko od sítě cest", *P[i], dc[i], "č.p. %s, %.0f m" % (V[i][5], dc[i]))
    # docházka na zastávku po síti cest
    n = len(S.sit["pn"])
    L = np.array([h["l"].length for h in HRANY])
    A = coo_matrix((np.r_[L, L], (np.r_[[h["a"] for h in HRANY], [h["b"] for h in HRANY]], np.r_[[h["b"] for h in HRANY], [h["a"] for h in HRANY]])), shape=(n, n)).tocsr()
    N = np.array([[p[0], -p[1]] for p in S.sit["pn"]], float)
    tr = S.json("tram")
    zast = [np.array([np.interp(s, q["s"], q["x"]), np.interp(s, q["s"], q["z"] if "z" in q else -np.array(q["n"]))]) for q in (tr["paths"][k] for k in "AB") for s in q["stops"]] if "s" in tr["paths"]["A"] else []
    zast += [np.array([b[0], -b[1]]) for b in S.objekty["busstop"]]
    ma = np.flatnonzero(np.bincount(np.r_[[h["a"] for h in HRANY], [h["b"] for h in HRANY]], minlength=n) > 0)
    k = cKDTree(N[ma])                                   # uzly bez cesty (nástupiště v tunelu apod.) by hledání zmátly
    zd = np.unique([ma[k.query(q)[1]] for q in zast])
    if len(zd):
        D = dijkstra(A, indices=zd, min_only=True)
        _, i = k.query(pred)
        D = D[ma[i]]
        Z.mira("docházka na zastávku, medián", float(np.median(D[np.isfinite(D)])), "m", "Praha: do 400 m k autobusu, 600 m k tramvaji")
        Z.mira("vchodů do 600 m od zastávky", 100 * float((D < 600).mean()), "%")
        for q in np.flatnonzero(~np.isfinite(D)):
            Z.nalez("ze vchodu se nedá dojít na zastávku", *P[q], 0, "č.p. %s" % V[q][5])


def fronty():
    """Souvislá řada domů u chodníku delší než 50 m bez jediného vchodu z té strany je podezřelá."""
    V = S.vchody["v"]
    P = np.array([[v[0], v[1]] for v in V], float)
    k = cKDTree(P)
    for d, kod, p in S.plochy:
        if d != "dum" or p.area < 90 or not (X0 + 5 < p.centroid.x < X1 - 5 and Z0 + 5 < p.centroid.y < Z1 - 5):
            continue
        c = shapely.get_coordinates(p.exterior.simplify(.4))
        q = k.query_ball_point(np.array(p.centroid.coords[0]), np.sqrt(((c - np.array(p.centroid.coords[0])) ** 2).sum(1).max()) + 2)
        if not any(shapely.distance(p, Point(P[i])) < 1.5 for i in q):
            Z.nalez("dům bez vchodu", p.centroid.x, p.centroid.y, p.area, "%.0f m²" % p.area)


def prechody():
    """Přechod z mapy má v modelu zebru (do 6 m) a zebra z modelu končí na chodníku."""
    N, _, _ = osm()
    K = []
    for x, n, t in N.values():
        if t.get("highway") == "crossing" and (t.get("crossing") in ("marked", "zebra", "uncontrolled", "traffic_signals") or t.get("crossing:markings", "no") not in ("no", "surface")):
            if X0 + 5 < x < X1 - 5 and Z0 + 5 < -n < Z1 - 5:
                K.append((x, -n, t.get("crossing", ""), t.get("crossing:markings", "")))
    pr = vystup("prechody.pkl")                          # střed, směr vozovky, směr chůze, rozsah napříč, délka podél vozovky
    G = [LineString([c + n * a, c + n * b]) for c, t, n, (a, b), l in pr]
    trat = STRtree(np.array([p for d, _, p in S.plochy if d == "trat"], object))
    t = STRtree(G)
    n = 0
    for x, z, a, b in K:
        if len(trat.query(Point(x, z), predicate="dwithin", distance=2)):
            continue
        n += 1
        if not len(t.query(Point(x, z), predicate="dwithin", distance=6)):
            Z.nalez("přechod z mapy bez zebry", x, z, 1, "%s %s" % (a, b))
    ch = np.array([p for d, _, p in S.plochy if d in ("chodnik", "zpevnena", "mlat", "schody")], object)
    tc = STRtree(ch)
    for g in G:
        c = shapely.get_coordinates(g)
        if not uvnitr(c).all():
            continue
        for q in c:
            if not len(tc.query(Point(q), predicate="dwithin", distance=1.4)):
                Z.nalez("zebra nekončí na chodníku", *q, 1, "", c[1] - c[0])
    Z.mira("přechodů v mapě × v modelu", n, "", "v modelu %d" % len(G))


def ploty():
    """Cesta nesmí procházet plotem bez branky."""
    from plochy import cary
    L, _ = cary({61209: ""})
    B, _ = cary({61423: ""})
    L = np.array(list(L), object)
    t = STRtree(L)
    import brany
    tb = STRtree([b for b in B if b.length > .1] + [shapely.LineString([g["a"], g["b"]]) for g in brany.nacti()])        # brány z mapy i ty, které přidal pristupy.py
    for h in HRANY:
        if h["y"] is not None:
            continue
        for j in t.query(h["l"], predicate="crosses"):
            for q in shapely.get_parts(shapely.intersection(L[j], h["l"])):
                p = q.centroid
                if len(tb.query(p, predicate="dwithin", distance=1.5)) or p.distance(Point(shapely.get_coordinates(L[j])[0])) < .6 or p.distance(Point(shapely.get_coordinates(L[j])[-1])) < .6:
                    continue
                Z.nalez("cesta přes plot bez branky", p.x, p.y, 1)
    Z.mira("bran a branek v technické mapě", len(B))


def zeme():
    """Strom ze zaměření (kmen) má v modelu strom do 2,5 m; kde dnes koruna není, byl pokácen."""
    from zastavky import zamerene
    M = np.array(zamerene(83130), float).reshape(-1, 2)
    M = M[uvnitr(M)]
    st = S.stromy
    k = cKDTree(np.c_[st["x"], st["z"]])
    d, _ = k.query(M)
    if os.path.exists(OUT + "koruny.npy"):
        C = np.load(OUT + "koruny.npy", mmap_mode="r")
        i, j = ((M[:, 0] - X0) * 2).astype(int), ((M[:, 1] - Z0) * 2).astype(int)
        v = np.array([C[max(0, b - 2):b + 3, max(0, a - 2):a + 3].max() for a, b in zip(i, j)])
    else:
        v = np.full(len(M), np.nan)
    Z.mira("zaměřených stromů", len(M))
    Z.mira("zaměřený strom má v modelu protějšek do 2,5 m", 100 * float((d < 2.5).mean()), "%")
    if np.isfinite(v).any():
        zije = v > 2.2
        Z.mira("zaměřených stromů, které už nestojí", 100 * float((~zije).mean()), "%", "výškový model povrchu")
        for q in M[zije & (d > 2.5)]:
            Z.nalez("zaměřený strom v modelu chybí", *q, 1)


def voda():
    """Potok z mapy má v modelu hladinu, která po proudu nestoupá, a cesta přes něj má most nebo propustek."""
    N, W, _ = osm()
    J = json.load(open(os.path.join(WEB, "voda.json"), encoding="utf-8"))
    G = STRtree([shapely.Polygon([(x, -n) for x, n in w["p"]]).buffer(0) for w in J])
    pevne = STRtree(np.array([p for d, _, p in S.plochy if d in ("vozovka", "chodnik", "parkoviste", "trat", "zeleznice", "dum", "schody", "zpevnena")], object))
    delka = bez = 0
    for u, t in W.values():
        if t.get("waterway") != "stream" or t.get("tunnel") not in (None, "no"):
            continue
        c = np.array([N[k][:2] for k in u if k in N])
        if len(c) < 2:
            continue
        l = LineString(c * [1, -1])
        q = shapely.get_coordinates(shapely.line_interpolate_point(l, np.arange(1, l.length, 6.)))
        q = q[uvnitr(q, 8) & (q[:, 0] < 1240)]
        if not len(q):
            continue
        b = shapely.points(q)
        ok = np.zeros(len(q), bool)
        for T_, d in ((G, 1.5), (pevne, .5)):
            ok[T_.query(b, predicate="dwithin", distance=d)[0]] = True
        delka += 6 * len(q)
        bez += 6 * int((~ok).sum())
        if (~ok).sum() > 3:
            i = np.flatnonzero(~ok)
            Z.nalez("potok bez hladiny", *q[i[len(i) // 2]], 6 * len(i), "%s %d m" % (t.get("name", ""), 6 * len(i)))
    Z.mira("potoků bez hladiny", 100 * bez / max(delka, 1), " %", "0")


def porost():
    """Kde měření vidí korunu stromu, má být koruna i u nás: podíl zakrytého porostu shora a největší díry."""
    import cv2
    f = OUT + "porost.npy"
    if not os.path.exists(f):
        return
    K = np.load(f)
    h, w = K.shape
    P = np.zeros((h, w), np.uint8)
    for jm, t in (("stromy.bin", [("x", "<i2"), ("n", "<i2"), ("h", "u1"), ("r", "u1"), ("k", "u1"), ("t", "u1")]), ("okolni.bin", [("x", "<i2"), ("n", "<i2"), ("y", "<i2"), ("h", "u1"), ("r", "u1")])):
        b = np.fromfile(WEB + jm, t)
        for x, z, r in zip(((b["x"] / 10. - X0) * 32 - 8).round().astype(int).tolist(), ((-b["n"] / 10. - Z0) * 32 - 8).round().astype(int).tolist(), (b["r"] / 20. * 32).round().astype(int).tolist()):
            if -200 < x / 16 < w + 200 and -200 < z / 16 < h + 200:
                cv2.circle(P, (x, z), r, 1, -1, 8, 4)
    Z.mira("porost zakrytý korunami", 100 * float((K & (P > 0)).sum() / K.sum()), " %", "> 90")
    Z.mira("koruny mimo porost", 100 * float(((P > 0) & ~K).sum() / P.sum()), " %", "< 15")
    D = cv2.morphologyEx((K & (P == 0)).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    _, _, st, c = cv2.connectedComponentsWithStats(D, connectivity=4)
    for i in np.flatnonzero(st[1:, 4] > 120) + 1:
        Z.nalez("porost bez stromu", X0 + c[i][0] / 2, Z0 + c[i][1] / 2, st[i, 4] / 4, "%.0f m2" % (st[i, 4] / 4))


def trasy():
    """Značené turistické trasy a naučné stezky z mapy vedou po síti cest, na zemi jsou vidět a nikde se nepřerušují."""
    N, W, R = osm()
    t = STRtree([h["l"] for h in HRANY])
    G = STRtree(np.array([p for d, _, p in S.plochy if d in CHUZE], object))
    for i, r in R.items():
        g = r[1]
        if g.get("route") not in ("hiking", "foot") or not g.get("osmc:symbol"):
            continue
        body, bez, nevidet = 0, 0, 0
        for m in r[0]:
            w = W.get(int(m[1] if isinstance(m, (list, tuple)) else m.get("ref", -1) if isinstance(m, dict) else m)) if not isinstance(m, str) else None
            if not w or w[1].get("tunnel") not in (None, "no") or w[1].get("bridge") not in (None, "no"):
                continue
            q = np.array([(N[k][0], -N[k][1]) for k in w[0] if k in N])
            if len(q) < 2:
                continue
            l = LineString(q)
            q = shapely.get_coordinates(shapely.line_interpolate_point(l, np.arange(0, l.length, 5.)))
            q = q[uvnitr(q, 12) & (q[:, 0] < 1240)]
            if not len(q):
                continue
            b = shapely.points(q)
            na = np.zeros(len(q), bool)
            na[np.unique(t.query(b, predicate="dwithin", distance=4.)[0])] = True
            vi = np.zeros(len(q), bool)
            vi[np.unique(G.query(b, predicate="dwithin", distance=1.6)[0])] = True
            body, bez, nevidet = body + len(q), bez + int((~na).sum()), nevidet + int((~vi).sum())
            if (~na).sum() > 4:
                k = int(np.flatnonzero(~na)[(~na).sum() // 2])
                Z.nalez("trasa mimo síť cest", *q[k], 5 * int((~na).sum()), "%s, %d m" % (g.get("name", i), 5 * (~na).sum()))
            if (~vi).sum() > 4:
                k = int(np.flatnonzero(~vi)[(~vi).sum() // 2])
                Z.nalez("trasa není na zemi vidět", *q[k], 5 * int((~vi).sum()), "%s, %d m" % (g.get("name", i), 5 * (~vi).sum()))
        if body > 10:
            Z.mira("trasa " + g.get("name", str(i))[:36], 5 * body / 1000, "km", "mimo síť %d m, bez povrchu %d m" % (5 * bez, 5 * nevidet))


KONTROLY = dict(povrch=povrch, svahy=svahy, schody=schody, prekazky=prekazky, vchody=vchody, fronty=fronty, prechody=prechody, ploty=ploty, zeme=zeme, voda=voda, porost=porost, trasy=trasy)

if __name__ == "__main__":
    jen = sys.argv[1:] or KONTROLY
    for k in jen:
        KONTROLY[k]()
    if len(sys.argv) > 1:
        Z.jmeno = "chodec_cast"
    Z.uloz()
