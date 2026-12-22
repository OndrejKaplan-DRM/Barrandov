"""Zeleň schovaná ve zpevněných plochách a pěší prostory schované ve vozovce.

Technická mapa vede některé velké plochy (okolí škol a obchodů, okraje parkovišť, náměstí) jako jedinou vozovku. Trávník se najde po bodech 20 cm:
živá zeleň v infračerveném snímku mimo koruny, nebo zelená barva na jarním snímku. Pěší prostor je část vozovky, kudy nevede žádná ulice
a neparkuje auto, zato tudy vedou cesty pro pěší nebo tam stojí lavičky. Volá se z druhy.py na konci: dopln(S) → S.
"""
import json
import os
import sys

import cv2
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon

from snimek_ploch import NX, NZ, PX, S as DILEC, X0 as OX, Z0 as OZ, cti
from spolecne import DATA, OUT, X0, Z0

sys.path.insert(0, os.environ.get("BARRANDOV_GEN", "/home/claude/barrandov/gen"))
ZPEV = ("vozovka", "parkoviste", "chodnik", "zpevnena")


def rozdel(S, kusy, druh, kod, jen=ZPEV, nejmin=.3):
    """Vyřízne z ploch vybraných druhů zadané kusy a dá jim nový druh."""
    if not kusy:
        return S, 0.
    K = shapely.union_all(np.array(kusy, object), grid_size=.01)
    K = np.array([g for g in shapely.get_parts(K) if g.geom_type == "Polygon"], object)
    t = STRtree(K)
    out, nove = [], []
    for s in S:
        j = t.query(s[2], predicate="intersects") if s[0] in jen else []
        if not len(j):
            out.append(s)
            continue
        u = shapely.union_all(K[j])
        nove += [g for g in shapely.get_parts(shapely.intersection(s[2], u, grid_size=.01)) if g.geom_type == "Polygon" and g.area > nejmin]
        out += [(s[0], s[1], g) for g in shapely.get_parts(shapely.difference(s[2], u, grid_size=.01)) if g.geom_type == "Polygon" and g.area > .02]
    out += [(druh, kod, g) for g in shapely.get_parts(shapely.union_all(nove, grid_size=.01)) if g.geom_type == "Polygon"]
    return out, sum(g.area for g in nove)


def zelen(S, nejmin=14.):
    """Souvislé skvrny zeleně ve vozovce a na parkovišti (obrysy v metrech); chodníky jsou zaměřené podrobně, tam zeleň patří korunám."""
    P = np.array([s[2] for s in S if s[0] in ZPEV[:2]], object)
    D = np.array([s[0] for s in S if s[0] in ZPEV[:2]])
    t = STRtree(P)
    C = np.load(OUT + "koruny.npy", mmap_mode="r") if os.path.exists(OUT + "koruny.npy") else None
    kusy = []
    n = int(DILEC * PX)
    for i in range(NX):
        for j in range(NZ):
            x0, z0 = OX + i * DILEC, OZ + j * DILEC
            b = shapely.box(x0, z0, x0 + DILEC, z0 + DILEC)
            k = t.query(b, predicate="intersects")
            if not len(k):
                continue
            L = np.zeros((n, n), np.uint8)
            for q in k:
                cv2.fillPoly(L, [np.round(((np.asarray(c.coords)[:, :2] - (x0, z0)) * PX - .5) * 16).astype(np.int32) for c in [P[q].exterior, *P[q].interiors]], 1 if D[q] in ("vozovka", "parkoviste") else 2, 8, 4)
            o = np.zeros((n, n, 3), np.uint8)
            for u in (0, 1):
                for v in (0, 1):
                    o[v * 1024:v * 1024 + 1024, u * 1024:u * 1024 + 1024] = cv2.resize(cti(DATA + "orto5/d_%d_%d.jpg" % (2 * i + u, 2 * j + v), 4096), (1024, 1024), interpolation=cv2.INTER_AREA)
            ir = cti(DATA + "infra/i_%d_%d.jpg" % (i, j), 2048).astype(np.float32)
            if not o.any() or not ir.any():
                continue
            ndvi = cv2.blur((ir[..., 2] - ir[..., 1]) / np.maximum(ir[..., 2] + ir[..., 1], 20), (5, 5))
            f = cv2.blur(o, (5, 5)).astype(np.float32)
            s = np.maximum(f.sum(2), 30)
            exg, hne = (2 * f[..., 1] - f[..., 2] - f[..., 0]) / s, (f[..., 2] - f[..., 0]) / s
            jas = s / 3
            h = np.zeros((n, n), np.float32)
            if C is not None:
                a, c = int((x0 - X0) * 2), int((z0 - Z0) * 2)
                w = int(DILEC * 2) + 1
                r = np.zeros((w, w), np.float32)
                q = np.asarray(C[max(c, 0):c + w, max(a, 0):a + w], np.float32)
                r[max(-c, 0):max(-c, 0) + q.shape[0], max(-a, 0):max(-a, 0) + q.shape[1]] = q
                h = cv2.warpAffine(r, np.float32([[.4, 0, 0], [0, .4, 0]]), (n, n), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
            z = (ndvi > .16) & (h < 1.7) & ((exg > .022) | (jas < 62) | (hne > .055)) | (exg > .05) & (jas > 60) & (ndvi > .06)
            z = (z & (L > 0)).astype(np.uint8)
            z = cv2.morphologyEx(z, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
            z = cv2.morphologyEx(z, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
            K, _ = cv2.findContours(z, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[-2:]
            for c in K:
                if cv2.contourArea(c) < nejmin * PX * PX * .8 or len(c) < 8:
                    continue
                g = Polygon((c[:, 0] + .5) / PX + (x0, z0)).buffer(0)
                g = g.buffer(-.5).buffer(.5).simplify(.3).buffer(.6, join_style="mitre").buffer(-.6, join_style="mitre")
                kusy += [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > nejmin and 2 * q.area / q.length > .8]
    # narovnat: úzké zbytky asfaltu mezi skvrnou a krajem plochy (do 1,4 m) patří k zeleni, obrys bez zubů, osa ulice zůstane volná
    V = shapely.union_all(P, grid_size=.01)
    O = osy_ulic()
    to = STRtree(O)
    out = []
    for g in shapely.get_parts(shapely.union_all(kusy, grid_size=.01)) if kusy else ():
        ven = shapely.difference(g.buffer(4), V)
        q = shapely.intersection(shapely.union(g, ven).buffer(1.4).buffer(-1.4), V)
        q = max(shapely.get_parts(q), key=lambda k: k.intersection(g).area, default=g)
        k = to.query(q, predicate="intersects")
        if len(k):
            q = shapely.difference(q, shapely.union_all(O[k]))
        for u in shapely.get_parts(q.buffer(-.6).buffer(.6, join_style="mitre", mitre_limit=2).simplify(.75)):
            u = shapely.intersection(u.buffer(0), V)
            out += [w for w in shapely.get_parts(u) if w.geom_type == "Polygon" and w.area > nejmin and 2 * w.area / w.length > .8]
    return out


def osy_ulic():
    """Pruh 2,3 m kolem os všech cest pro auta: tam zeleň není, i když ji zakrývá listí."""
    import geo
    N, W, _ = geo.osm()
    o = []
    for n, t in W.values():
        if t.get("highway") in ("service", "track", "residential", "living_street", "unclassified", "tertiary", "secondary", "primary", "trunk", "tertiary_link", "secondary_link", "primary_link", "trunk_link"):
            q = [(N[i][0], -N[i][1]) for i in n if i in N]
            if len(q) > 1:
                o.append(LineString(q).buffer(2.3, cap_style="flat"))
    return np.array(o, object)


def pesi(S):
    """Části vozovky bez ulice a bez aut, kterými vedou pěší cesty nebo kde jsou lavičky."""
    import geo
    N, W, _ = geo.osm()
    V = shapely.union_all(np.array([s[2] for s in S if s[0] == "vozovka"], object), grid_size=.01)
    J = json.load(open(OUT + "site0.json", encoding="utf-8"))
    L = [Point(x, -n) for x, n, t in N.values() if t and t.get("amenity") in ("bench", "waste_basket")] + [Point(o[0], -o[1]) for o in json.load(open(OUT + "objekty0.json", encoding="utf-8"))["lavicky"]]
    ulice = [LineString([(x, -n) for x, n, *_ in e[7]]).buffer(e[11] / 2 + 2.8) for e in J["edges"] if not e[10]]
    for n, t in W.values():
        if t.get("highway") in ("service", "track", "residential", "living_street", "unclassified", "tertiary", "secondary", "primary", "trunk"):
            q = [(N[i][0], -N[i][1]) for i in n if i in N]
            if len(q) > 1:
                ulice.append(LineString(q).buffer(4.2))
    A = np.fromfile(OUT + "auta0.bin", dtype=[("x", "<i2"), ("n", "<i2"), ("r", "u1", 6)])
    auta = shapely.points(A["x"] / 10., -A["n"] / 10.)
    ulice.append(shapely.union_all(shapely.buffer(auta, 5.2)))
    R = shapely.difference(V, shapely.union_all(ulice, grid_size=.01), grid_size=.01).buffer(-1.6).buffer(1.6, join_style="mitre", mitre_limit=1.6)
    R = shapely.intersection(R, V, grid_size=.01)
    Q = [LineString([(x, -n) for x, n in e[3]]) for e in J["pe"] if len(e[3]) > 1 and e[2] in (0, 3)]
    tq, tl = STRtree(Q), STRtree(L)
    out = []
    for g in shapely.get_parts(R):
        if g.geom_type != "Polygon" or g.area < 45:
            continue
        b = sum(Q[k].intersection(g).length for k in tq.query(g, predicate="intersects"))
        l = len(tl.query(g, predicate="contains"))
        if l > 1 or b > 24 and b > .55 * np.sqrt(g.area):
            out.append(g)
    return out


def prouzky(S, mez=.30, nejvic=8.):
    """Proužky užší než mez, které zbyly mezi čarami mapy, dostanou druh souseda s nejdelší společnou hranicí (jinak z nich je lem u zdi)."""
    g = np.array([s[2] for s in S], object)
    a = shapely.area(g)
    uz = (2 * a / np.maximum(shapely.length(g), 1e-9) < mez) & (a < nejvic) & np.array([s[0] not in ("dum", "schody") for s in S])
    t = STRtree(g)
    n = 0
    for i in np.flatnonzero(uz):
        b = g[i].buffer(.05)
        j = np.array([k for k in t.query(b, predicate="intersects") if not uz[k] and S[k][0] not in ("dum", "stavba")], int)
        if len(j):
            k = j[np.argmax(shapely.area(shapely.intersection(g[j], b)))]
            S[i] = (S[k][0], S[k][1], g[i])
            n += 1
    return S, n


def dopln(S):
    S, n = prouzky(list(S))
    print("úzkých proužků připojeno k sousedům:", n)
    K = zelen(S)
    S, m = rozdel(S, K, "trava", 300, ZPEV[:2])
    print("zeleň ve zpevněných plochách: %d skvrn, %.0f m²" % (len(K), m))
    K = pesi(S)
    S, m = rozdel(S, K, "chodnik", 702, ("vozovka",))
    print("pěší prostory ve vozovce: %d, %.0f m²" % (len(K), m), [(round(g.representative_point().x), round(g.representative_point().y), round(g.area)) for g in sorted(K, key=lambda g: -g.area)[:10]])
    return S


if __name__ == "__main__":                               # zkouška nad hotovými plochami
    import pickle

    from spolecne import vystup
    S = dopln(vystup("plochy0.pkl"))
    pickle.dump(S, open(sys.argv[1] if len(sys.argv) > 1 else "/tmp/plochy0_skvrny.pkl", "wb"))
