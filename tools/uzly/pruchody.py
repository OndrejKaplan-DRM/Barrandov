"""Průchody, průjezdy, podloubí a zapuštěné vchody: kde je v přízemí domu prázdno.

Obrys domu v mapě je obrys horních pater. Skryté hrany 61810 ukazují zeď přízemí pod nimi. Dům se jimi rozřeže a plochy mezi
vnější hranou a zdí přízemí jsou volné, když jimi vede cesta, mají značku podchodné stavby, nebo tvoří úzký pás u fasády.
"""
import numpy as np
import shapely
from shapely import STRtree

from mostni import jen_plochy
from spolecne import X0, X1, Z0, Z1
from zdroje import PODCHODNA, PRUCHOD, SLOUP

NEJSIRSI = 5.5                                           # širší pás bez cesty a značky je spíš jádro domu než podloubí


def prodluz(l, o=.7):
    c = shapely.get_coordinates(l)
    a, b = c[0] - c[1], c[-1] - c[-2]
    return shapely.LineString(np.vstack([c[0] + a / max(np.linalg.norm(a), 1e-9) * o, c, c[-1] + b / max(np.linalg.norm(b), 1e-9) * o]))


def pudorysy(Z, oblasti):
    """Půdorysy domů z 3D modelu, které zasahují do oblastí: [(polygon, výška nejvyššího bodu)]."""
    from budovy0 import nacti_b, pudorys
    B, _ = nacti_b()
    U = shapely.union_all([g.buffer(3) for g in oblasti])
    shapely.prepare(U)
    out = []
    for t in B.values():
        c = t.reshape(-1, 3)
        x0, z0, x1, z1 = c[:, 0].min(), c[:, 2].min(), c[:, 0].max(), c[:, 2].max()
        if U.intersects(shapely.box(x0, z0, x1, z1)):
            p = pudorys(t)
            if not p.is_empty:
                out.append((p, float(c[:, 1].max())))
    return out


def podle_domu(Z, V, D):
    """Srovná volná přízemí na skutečné fasády: mapa a 3D model domu se liší o desítky centimetrů. Kde nad plochou dům nestojí, není to průchod."""
    P = pudorysy(Z, [v["plocha"] for v in V])
    t, tD = STRtree([p for p, _ in P]), STRtree(D)
    out = []
    for v in V:
        g = v["plocha"]
        c = g.representative_point()
        y0 = float(Z.vyska(np.array([c.x]), np.array([c.y]))[0])
        j = [q for q in t.query(g, predicate="intersects") if P[q][1] > y0 + v["vyska"] + .5]
        if not j:
            continue
        dum = shapely.union_all([P[q][0].buffer(.03, join_style="mitre") for q in j]).buffer(-.03, join_style="mitre")
        plne = shapely.union_all([D[q] for q in tD.query(g.buffer(1.), predicate="intersects")]).difference(shapely.union_all([w["plocha"].buffer(.01) for w in V if w["plocha"].dwithin(g, .02)]))
        f = jen_plochy(shapely.difference(jen_plochy(shapely.intersection(g.buffer(.75, join_style="mitre"), dum)), jen_plochy(plne), grid_size=.005)).buffer(-.08, join_style="mitre").buffer(.08, join_style="mitre")
        q = [x for x in shapely.get_parts(f) if x.geom_type == "Polygon" and x.area > .8 and x.intersection(g).area > .4]
        if not q:
            continue
        f = max(q, key=lambda x: x.area)
        if f.area < .45 * g.area:
            continue
        h = shapely.intersection(f.boundary, dum.boundary.buffer(.04))
        ostatni = [P[q_][0] for q_ in t.query(f.buffer(.3), predicate="intersects") if q_ not in j]
        if ostatni:
            h = shapely.difference(h, shapely.union_all(ostatni).buffer(.15))
        K = [x for x in shapely.get_parts(shapely.line_merge(h) if h.geom_type == "MultiLineString" else h) if x.geom_type == "LineString" and x.length > .7]
        if not K:
            continue
        v["plocha"], v["hrany"], v["puvodni"] = f, [shapely.get_coordinates(x) for x in K], g
        out.append(v)
    # sousední volné plochy téhož domu patří k sobě
    hot = []
    for v in out:
        for w in hot:
            if w["dum"] == v["dum"] and w["plocha"].buffer(.03).intersection(v["plocha"].buffer(.03)).area > .05 and w["druh"] == v["druh"]:
                spoj = shapely.union_all([w["plocha"].buffer(.02), v["plocha"].buffer(.02)]).buffer(-.02)
                if spoj.geom_type == "Polygon":
                    vn = spoj.boundary.buffer(.05)
                    w["plocha"] = spoj
                    H = [x for e in w["hrany"] + v["hrany"] for x in shapely.get_parts(shapely.intersection(shapely.LineString(e), vn)) if x.geom_type == "LineString" and x.length > .5]
                    w["hrany"] = [shapely.get_coordinates(x) for x in H]
                    break
        else:
            hot.append(v)
    return hot


def druh_cesty(t):
    if t.get("highway") in ("service", "residential", "unclassified", "tertiary", "living_street"):
        return "vozovka"
    return "chodnik"


def najdi(Z):
    """[dict(plocha, druh: pruchod | prujezd | podloubi | vyklenek, vyska, povrch, dum)]."""
    S, _ = Z.plochy
    D = np.array([s[2] for s in S if s[0] == "dum"], object)
    tD = STRtree(D)
    L = Z.linie[PRUCHOD]
    C = [(l, a) for l, a in Z.cesty(shapely.box(-2100, -1600, 2500, 1300), lambda t: t.get("highway") not in (None, "proposed", "corridor", "elevator") and t.get("indoor") != "yes"
                                    and (t.get("tunnel") not in (None, "no") or t.get("covered") not in (None, "no")))]
    # čáry pod mosty patří mostům
    M = shapely.union_all([m["obrys"].buffer(1.) for m in Z.mosty.values()])
    L = np.array([l for l in L if not l.intersects(M)], object)
    tL, tC = STRtree(L), STRtree([l for l, _ in C])
    Zn = Z.body.get(PODCHODNA, np.zeros((0, 3)))
    tZ = STRtree(shapely.points(Zn[:, 0], Zn[:, 1]))
    out = []
    uvnitr = shapely.box(X0 + 4, Z0 + 4, X1 - 4, Z1 - 4)
    for k, d in enumerate(D):
        if not uvnitr.contains(d):                       # na okraji modelu už není terén
            continue
        i = tL.query(d.buffer(.15), predicate="intersects")
        c = [q for q in tC.query(d, predicate="intersects") if shapely.intersection(C[q][0], d).length > 2.5]
        if not len(i) and not c:
            continue
        rez = [prodluz(l) for l in L[i]]
        for q in c:                                      # cesta skrz dům bez zaměřených zdí: pruh podle druhu cesty
            l, a = C[q]
            w = {"vozovka": 6.4, "chodnik": 3.}[druh_cesty(a)]
            if not any(shapely.intersection(x, shapely.intersection(l, d).buffer(6.5)).length > 3 for x in L[i]):
                rez.append(shapely.intersection(l, d.buffer(1)).buffer(w / 2, cap_style="flat").boundary)
        F = shapely.get_parts(shapely.polygonize([shapely.union_all([d.boundary, *rez], grid_size=.01)]))
        F = [f for f in F if f.area > .6 and d.buffer(.02).contains(f.representative_point())]
        if len(F) < 2:
            continue
        soused = [D[j] for j in tD.query(d, predicate="dwithin", distance=.05) if j != k]
        ven = d.boundary if not soused else shapely.difference(d.boundary, shapely.union_all(soused).buffer(.08))
        jadro = max(F, key=lambda f: f.area)
        for f in F:
            volna = shapely.intersection(f.boundary, ven.buffer(.03)).length
            if volna < .7:
                continue
            sk = shapely.union_all([x for x in L[i]]) if len(i) else shapely.LineString()
            skryta = shapely.intersection(f.boundary, sk.buffer(.05)).length
            cesty = [C[q] for q in c if shapely.intersection(C[q][0], f).length > .6 * min(shapely.intersection(C[q][0], d).length, 6)]
            zn = len(tZ.query(f.buffer(.25), predicate="intersects"))
            sirka = 2 * f.area / f.length
            pas = f is not jadro and sirka < NEJSIRSI / 2 * 1.15 and skryta > .22 * f.length
            if not (cesty or pas or zn and f is not jadro and f.area < 400):
                continue
            if f is jadro and not cesty or f.area > 1500:
                continue
            auto = any(druh_cesty(a) == "vozovka" for _, a in cesty)
            # průchod: volné hrany na dvou protilehlých stranách
            h = shapely.intersection(f.boundary, ven.buffer(.03))
            K = [g for g in shapely.get_parts(shapely.line_merge(h) if h.geom_type == "MultiLineString" else h) if g.length > .7]
            skrz = len(K) > 1
            druh = "prujezd" if auto else "pruchod" if skrz and (cesty or sirka > 1.) else "vyklenek" if f.area < 9 else "podloubi"
            out.append(dict(plocha=shapely.set_precision(f, .005), druh=druh, vyska=4.2 if auto else 2.45 if druh == "vyklenek" else 2.9, povrch="vozovka" if auto else "chodnik", dum=k, obrys=d,
                            hrany=[shapely.get_coordinates(g) for g in K], sirka=sirka))
    out = podle_domu(Z, out, D)
    for o in out:
        p = Z.body.get(SLOUP, np.zeros((0, 3)))
        m = shapely.contains_xy(o["plocha"].buffer(.6), p[:, 0], p[:, 1])
        o["sloupy"] = p[m, :2]
    return out
