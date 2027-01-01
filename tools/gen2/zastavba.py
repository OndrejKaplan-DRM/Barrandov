"""Zástavba a cesty mladší než podklady (technická mapa 1994–2024 a 3D model města je ještě nemají).

Zdroje: registr budov RÚIAN (podlaží, byty, rok), OSM (obrysy, ulice, chodníky, parkoviště), snímek z března 2025 (co už stojí a kde je tráva).
dopln(S) přidá do mozaiky ploch nové ulice, parkoviště, chodníky, pěšiny a půdorysy domů; domy() vrátí tělesa pro budovy.py
ve stejném tvaru jako 3D model města: {id: trojúhelníky (n, 3, 3) v UTM}, {id: vlastnosti}, {id: (rok, podlaží, byty)}.
"""
import collections
import os
import sys

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

from spolecne import O, OUT, X0, X1, Z0, Z1, nacti, uloz, vystup  # noqa: E402

PESI = ("footway", "path", "pedestrian", "steps", "cycleway")
NEZPEV = ("ground", "grass", "dirt", "earth", "unpaved", "sand", "mud", "woodchips")
MLAT = ("compacted", "fine_gravel", "gravel", "pebblestone")
SIRKA = dict(primary=7.2, secondary=7., tertiary=6.6, residential=6., unclassified=5.5, living_street=4.6, service=4., primary_link=4.6, secondary_link=4.6, tertiary_link=4.6)
ZEM0 = 300.                                              # posun výšky scény

# Zóny, kde se od zaměření změnilo uspořádání ulic: stará vozovka, zpevněné plochy a trávník pryč, vše znovu z mapy a ze snímku
ZONY = [
    ("Kaufland a kruhový objezd U Náhonu", [(-1806, 1075), (-1806, 998), (-1790, 955), (-1764, 930), (-1705, 910), (-1642, 884.5), (-1590, 863.8), (-1549, 845.5), (-1520, 833.8), (-1516, 841), (-1526, 855),
                                            (-1519, 878.5), (-1535, 890), (-1565, 915), (-1584, 931), (-1604, 955), (-1665, 1000), (-1690, 1026), (-1718, 1057.5), (-1755, 1095), (-1792, 1112)]),
]
# Výška a druh domů, které registr ještě nezná (podle snímku, sousedů a účelu): těžiště → (podlaží nebo výška v m, druh)
RUCNE = {(-1726, 995): (8.4, "obchod"), (-1644, 921): (6.2, "obchod"), (878, 355): (16., "hala"), (861, 368): (10., "hala"), (-2, -507): (9.5, "prelivka"), (715, 497): (11., "hala"),
         (-1295, 442): (6, "byty"), (-1254, 454): (6, "byty"), (-919, 649): (1, "garaz"), (-904, 646): (6, "byty"), (-936, 179): (9, "byty"), (-989, 187): (9, "byty"), (-892, 174): (9, "byty"), (-839, 167): (9, "byty"),
         (35, 164): (3, "skola"), (-1004, 659): (7, "stavba"), (-998, 578): (7, "stavba"), (-1262, 582): (6, "stavba"), (-1322, 534): (6, "stavba"), (-1247, 612): (6, "stavba"), (-1219, 621): (6, "stavba"),
         (495, -72): (5, "stavba"), (681, -534): (3, "stavba")}
NE = {(-866, 171), (-962, 183), (-748, 443), (-731, 568), (-671, 343), (-600, 320), (435, -237), (427, -245), (38, -204), (42, -215), (-216, -79), (-225, -88)}   # podzemní garáže a střechy zastávek
STUPNE = {(-989, 187), (-936, 179), (-892, 174), (-839, 167)}          # domy v Devonské: konce klesají terasami


def poly(N, w):
    p = geo.pts(N, w)
    if len(p) < 4:
        return None
    g = Polygon(np.c_[p[:, 0], -p[:, 1]])
    g = g if g.is_valid else shapely.make_valid(g)
    g = [q for q in shapely.get_parts(g) if q.geom_type == "Polygon"]
    return max(g, key=lambda q: q.area) if g else None


def pudorysy3d():
    """Půdorysy domů z 3D modelu města (jen jednou, ~1 min)."""
    f = OUT + "pudorysy3d.pkl"
    if not os.path.exists(f):
        from budovy0 import pudorys
        B, _ = nacti("bud3d.pkl")
        D = {}
        for k, q in B.items():
            p = pudorys(np.stack([q[..., 0] - O[0], q[..., 2] - ZEM0, O[1] - q[..., 1]], -1))
            if not p.is_empty and p.area > 3:
                D[k] = p
        uloz("pudorysy3d.pkl", D)
    return vystup("pudorysy3d.pkl")


def ruian():
    R = nacti("ruian_objekty.pkl")
    G, A = [], []
    for r in R:
        q = (r.get("geometry") or {}).get("rings")
        if q:
            g = Polygon(np.array(q[0]) * [1, -1] + [-O[0], O[1]]).buffer(0)
            if not g.is_empty:
                G.append(g)
                A.append(r["attributes"])
    return np.array(G, object), A


def blizko(tab, c, d=9.):
    for k in tab:
        if abs(k[0] - c.x) < d and abs(k[1] - c.y) < d:
            return k
    return None


def nove_domy(S):
    """Seznam nových domů: dict(p půdorys, n podlaží nebo None, h výška, druh, rok, byty, id)."""
    N, W, _ = geo.osm()
    D3 = np.array(list(pudorysy3d().values()), object)
    H = np.concatenate([shapely.make_valid(D3), np.array([s[2] for s in S if s[0] in ("dum", "stavba")], object)])
    t = STRtree(H)
    G, A = ruian()
    tr = STRtree(G)
    out = []
    for i, (n, tg) in W.items():
        b = tg.get("building")
        if not b or b in ("roof", "carport", "no", "garages") or n[0] != n[-1]:
            continue
        g = poly(N, W[i])
        if g is None or g.area < 38:
            continue
        c = g.centroid
        if not (X0 + 4 < c.x < 1240 and Z0 + 4 < c.y < Z1 - 4):
            continue
        q = t.query(g)
        kryto = shapely.union_all(shapely.intersection(H[q], g)).area / g.area if len(q) else 0
        if kryto > (.33 if g.area > 300 else .22) or blizko(NE, c):
            continue
        k = [j for j in tr.query(c, predicate="within")]
        a = A[k[0]] if k else {}
        r = RUCNE.get(blizko(RUCNE, c)) if blizko(RUCNE, c) else None
        patra = a.get("pocetpodlazi") or (int(float(tg["building:levels"])) if tg.get("building:levels") else None)
        druh = r[1] if r else ("byty" if (a.get("pocetbytu") or 0) > 3 or b in ("apartments",) or b == "residential" and g.area > 330 else "rd" if a.get("zpusobvyuzitikod") == 7 or b in ("house", "residential", "detached") else "bouda")
        if r and isinstance(r[0], float):
            h, patra = r[0], None
        else:
            patra = (r[0] if r and not a.get("pocetpodlazi") else patra) or (2 if druh == "rd" else 1)
            h = patra * (3.05 if druh in ("byty", "stavba") else 3.4 if druh == "skola" else 2.95) + (.7 if druh in ("byty", "stavba", "skola") else .4)
        rok = a.get("dokonceni")
        rok = int(1970 + rok / 1000 / 31556952) if rok else 2025 if druh in ("byty", "obchod", "hala", "stavba") else None
        out.append(dict(p=shapely.geometry.polygon.orient(shapely.simplify(g, .05)), n=patra, h=float(h), druh=druh, rok=rok, byty=a.get("pocetbytu"), id=900000 + len(out), osm=i, stupne=blizko(STUPNE, c) is not None,
                        jmeno=tg.get("name"), stavba=b == "construction"))
    uloz("nove_domy.pkl", out)
    return out


def hranol(p, y0, y1, ot=None):
    """Stěny a rovná střecha: trojúhelníky (n, 3, 3) v pořadí x, výška, z scény."""
    T = []
    for r in [p.exterior, *p.interiors]:
        c = np.asarray(r.coords)
        for a, b in zip(c[:-1], c[1:]):
            A, B = (a[0], y0, a[1]), (b[0], y0, b[1])
            C, D = (b[0], y1, b[1]), (a[0], y1, a[1])
            T += [(A, B, C), (A, C, D)]
    for q in shapely.get_parts(shapely.constrained_delaunay_triangles(p)):
        c = np.asarray(q.exterior.coords)[:3]
        T.append(tuple((x, y1, z) for x, z in c))
    return np.array(T, float)


def teren():
    """Výška terénu scény v bodě (vyrobená mřížka po metru)."""
    f = OUT + "vyska.npy"
    H = np.load(f if os.path.exists(f) else OUT + "vyska0.npy", mmap_mode="r")

    def v(x, z):
        i, j = int(np.clip(x - X0 - .5, 0, H.shape[1] - 1)), int(np.clip(z - Z0 - .5, 0, H.shape[0] - 1))
        return float(H[j, i])
    return v


def domy():
    """Tělesa nových domů pro budovy.py: {id: trojúhelníky v UTM}, {id: vlastnosti}, {id: (rok, podlaží, byty)}."""
    B, A, R = {}, {}, {}
    if not os.path.exists(OUT + "nove_domy.pkl"):
        return B, A, R
    vyska = teren()
    KOD = dict(byty="bytové domy", rd="rodinné domy", obchod="obchodní zařízení", hala="výrobní a skladové haly", bouda="ostatní", skola="školy základní", stavba="bytové domy", garaz="garáže", prelivka="sportovní haly")
    for d in vystup("nove_domy.pkl"):
        p = d["p"]
        c = np.asarray(p.exterior.coords)
        y = np.array([float(vyska(*q)) for q in c])
        dno, zem = float(y.min()) - 1.2, float(np.median(y))
        T = []
        if d["stupne"]:                                  # registr počítá i podzemní podlaží, střecha je podle fotky o patro níž (devonska.py)
            d = dict(d, h=d["h"] - 3.05)
        if d["stupne"] and d["n"] and d["n"] > 5:        # terasové konce: jádro plné výšky, k jihu i k severu dva nižší stupně
            m = shapely.minimum_rotated_rectangle(p)
            q = np.asarray(m.exterior.coords)
            e = q[1] - q[0] if np.hypot(*(q[1] - q[0])) > np.hypot(*(q[2] - q[1])) else q[2] - q[1]
            e = e / np.hypot(*e) * np.sign(e[1])         # podélná osa směrem na jih (z roste)
            u = c @ e
            L = np.ptp(u)
            n0 = np.array([-e[1], e[0]])
            st = p.centroid
            for f0, f1, m_ in ((0., .07, 2), (.07, .15, 1), (.15, .775, 0), (.775, .975, 1), (.975, 1., 2)):
                a, b = u.min() + f0 * L - (.5 if f0 == 0 else 0), u.min() + f1 * L + (.5 if f1 == 1 else 0)
                s = np.array([st.x, st.y])
                s0 = s - e * (s @ e)
                pas = Polygon([s0 + e * a + n0 * 60, s0 + e * b + n0 * 60, s0 + e * b - n0 * 60, s0 + e * a - n0 * 60])
                for g in shapely.get_parts(shapely.intersection(p, pas)):
                    if g.geom_type == "Polygon" and g.area > 2:
                        T.append(hranol(shapely.geometry.polygon.orient(g), dno, zem + d["h"] - m_ * 3.05))
        elif d["druh"] == "byty" and d["n"] and d["n"] >= 7 and p.area > 420:                       # ustupující poslední podlaží
            T.append(hranol(p, dno, zem + d["h"] - 3.05))
            v = p.buffer(-2.3, join_style="mitre")
            for g in shapely.get_parts(v):
                if g.geom_type == "Polygon" and g.area > 60:
                    T.append(hranol(shapely.geometry.polygon.orient(g), zem + d["h"] - 3.05, zem + d["h"]))
        else:
            T.append(hranol(p, dno, zem + d["h"]))
        T = np.concatenate(T)
        B[d["id"]] = np.stack([T[..., 0] + O[0], O[1] - T[..., 2], T[..., 1] + ZEM0], -1)
        A[d["id"]] = [(dict(KOD_label=KOD[d["druh"]], POCET_PODLAZI=d["n"], NOVA_BUDOVA=1), [])]
        R[d["id"]] = (d["rok"], d["n"], d["byty"])
    return B, A, R


def cesty(ND):
    """Osy ulic a cest z mapy s šířkou, druhem plochy a kódem. Ulice ve výstavbě se počítají jen u domů, které registr vede jako hotové."""
    N, W, _ = geo.osm()
    V, C = [], []
    hot = STRtree(np.array([d["p"] for d in ND if d["druh"] == "byty"], object))
    for i, (n, t) in W.items():
        h = t.get("highway")
        if not h or t.get("area") == "yes" or t.get("tunnel") in ("yes", "building_passage") or t.get("indoor") == "yes" or t.get("bridge") not in (None, "no") or int(float(t.get("layer", 0) or 0)) != 0:
            continue
        p = geo.pts(N, W[i])
        if len(p) < 2:
            continue
        p = np.c_[p[:, 0], -p[:, 1]]
        if p[:, 0].max() < X0 or p[:, 0].min() > 1240 or p[:, 1].max() < Z0 or p[:, 1].min() > Z1:
            continue
        if h == "construction":
            if t.get("construction") not in SIRKA or not len(hot.query(LineString(p), predicate="dwithin", distance=30)):
                continue
            h = t["construction"]
        s = t.get("surface")
        w = None
        try:
            w = float(str(t.get("width", "")).replace("m", "").replace(",", "."))
        except ValueError:
            pass
        if h in SIRKA and s not in NEZPEV + MLAT and not (h == "service" and t.get("access") in ("private", "no") and s is None):
            pr = int(float(t.get("lanes", 0) or 0))
            w0 = SIRKA[h] if not (t.get("oneway") == "yes" and h in ("residential", "service", "tertiary", "living_street")) else min(SIRKA[h], 4.4)
            if t.get("junction") == "roundabout":
                w0 = 6.2
            if t.get("service") == "parking_aisle":
                w0 = 5.6
            if pr > 2:
                w0 = max(w0, pr * 3.2)
            V.append((LineString(p), w or w0, "vozovka", 701))
        elif h in PESI or h == "track" or h in SIRKA:
            if h == "steps":
                continue                                 # schody staví stavby_uzly.py
            if s in NEZPEV or s is None and h in ("path", "track"):
                C.append((LineString(p), min(w or (2.4 if h == "track" else 1.15), 3.2), "chodnik", 799))
            elif s in MLAT:
                C.append((LineString(p), min(w or (2.6 if h == "track" else 1.9), 4.), "chodnik", 798))
            else:
                C.append((LineString(p), w or (2.2 if h != "cycleway" else 2.8), "chodnik", 702))
    return V, C


def rozsekej(P, krok=96.):
    """Obří propojené plochy (síť ulic má 100 tisíc vrcholů) na dlaždice, aby místní výpočty zůstaly místní."""
    o = []
    for p in P:
        x0, y0, x1, y1 = p.bounds
        if max(x1 - x0, y1 - y0) < 1.6 * krok:
            o.append(p)
            continue
        for i in range(int(x0 // krok), int(x1 // krok) + 1):
            for j in range(int(y0 // krok), int(y1 // krok) + 1):
                q = shapely.clip_by_rect(p, i * krok, j * krok, (i + 1) * krok, (j + 1) * krok)
                o += [g for g in shapely.get_parts(shapely.make_valid(q)) if g.geom_type == "Polygon" and g.area > 1e-4]
    return np.array(o, object)


def casti(g, mez=.4):
    return [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > mez]


def zelen_ze_snimku(G):
    """Je na snímku pod dílkem tráva? (jarní zeleň bez listí na snímku 5 cm nebo NDVI)"""
    import cv2

    import znaceni5 as Z5
    from spolecne import DATA
    out = np.zeros(len(G), bool)
    for k, g in enumerate(G):
        c = shapely.point_on_surface(g) if g.area < 400 else None
        P = [c] if c is not None else [p for p in shapely.points(np.random.default_rng(k).uniform(g.bounds[:2], g.bounds[2:], (90, 2))) if g.contains(p)][:24]
        z = 0
        for p in P:
            im = Z5.orto5(p.x - .6, p.y - .6, 24).astype(np.float32).reshape(-1, 3).mean(0)
            i, j = int((p.x + 2048) // 409.6), int((p.y + 1433.6) // 409.6)
            ir = cv2.imread(DATA + "infra/i_%d_%d.jpg" % (i, j)) if (i, j) != getattr(zelen_ze_snimku, "kl", None) else None
            if ir is not None:
                zelen_ze_snimku.kl, zelen_ze_snimku.im = (i, j), ir
            ir = zelen_ze_snimku.im
            u, v = int((p.x + 2048 - i * 409.6) * 5), int((p.y + 1433.6 - j * 409.6) * 5)
            q = ir[max(0, v - 3):v + 4, max(0, u - 3):u + 4].astype(np.float32).reshape(-1, 3).mean(0)
            nd = (q[2] - q[1]) / max(q[2] + q[1], 20)
            ex = (2 * im[1] - im[0] - im[2]) / max(im.sum(), 30)
            hnede = im[2] - im[0] > 14                   # hlína a suchá tráva; asfalt a dlažba jsou šedé
            z += nd > .03 or ex > .03 or hnede and nd > -.09
        out[k] = z > .5 * max(len(P), 1)
    return out


def dopln(S):
    """Vloží nové věci do mozaiky S [(druh, kód, polygon)] a vrátí novou mozaiku."""
    N, W, _ = geo.osm()
    ND = nove_domy(S)
    print("nových domů", len(ND), collections.Counter(d["druh"] for d in ND), "plocha %.0f m2" % sum(d["p"].area for d in ND))
    # 1) zóny s novým uspořádáním: staré tvrdé plochy a trávník ven
    zony = [Polygon(z) for _, z in ZONY]
    for z in zony:
        o = []
        for d, k, p in S:
            if d in ("vozovka", "parkoviste", "zpevnena", "trava", "pole", "les") and p.intersects(z):
                o += [(d, k, q) for q in casti(shapely.difference(p, z, grid_size=.005), .05)]
            else:
                o.append((d, k, p))
        S = o
    Zu = shapely.union_all(np.array(zony, object))
    F = np.array([s[2] for s in S], object)
    D = np.array([s[0] for s in S])
    tv = np.isin(D, ("vozovka", "parkoviste", "chodnik", "zpevnena", "trat", "zeleznice", "dum", "stavba", "voda", "hriste"))
    T = F[tv]
    Tm = rozsekej(T)
    tt = STRtree(Tm)
    dum = shapely.union_all(np.array([d["p"] for d in ND], object), grid_size=.01)

    def mimo(l, r):
        q = tt.query(l, predicate="dwithin", distance=r + .1)
        x = shapely.difference(l, shapely.union_all(shapely.buffer(Tm[q], r, quad_segs=2))) if len(q) else l
        return [g for g in shapely.get_parts(x) if g.geom_type == "LineString"]
    V, C = cesty(ND)
    nv, np_, nc = [], [], []
    m = 0.
    for l, w, _, _ in V:
        for g in mimo(l, .35):
            if g.length > (5 if g.intersects(Zu) else 9):
                m += g.length
                nv.append(shapely.buffer(g, w / 2, cap_style="square" if not g.intersects(Zu) else "round", join_style="round", quad_segs=6))
    print("nové ulice %.0f m" % m, end=", ")
    nv = shapely.union_all(np.array(nv, object), grid_size=.01)
    # nároží křižovatek: konkávní rohy zaoblit poloměrem 5 m, i proti staré vozovce
    vm = rozsekej(F[np.isin(D, ("vozovka", "parkoviste"))])
    vv = vm[STRtree(vm).query(shapely.buffer(nv, 12), predicate="intersects")]
    vse = shapely.union_all(np.r_[vv, [nv]], grid_size=.01) if len(vv) else nv
    zaob = shapely.intersection(shapely.buffer(shapely.buffer(vse, 5., quad_segs=8), -5., quad_segs=8), shapely.buffer(nv, 7.))
    nv = shapely.difference(shapely.union_all([nv, zaob]), dum)
    # 2) parkoviště z mapy
    for i, (n, t) in W.items():
        if t.get("amenity") == "parking" and n[0] == n[-1] and t.get("parking") not in ("underground", "multi-storey", "rooftop") and t.get("building") is None:
            g = poly(N, W[i])
            if g is None or not (X0 < g.centroid.x < 1240 and Z0 < g.centroid.y < Z1):
                continue
            np_.append(g)
    np_ = shapely.union_all(np.array(np_, object), grid_size=.01)
    pes = {}
    m = collections.Counter()
    for l, w, _, k in C:
        for g in mimo(l, .5 if k == 702 else .25):
            if g.length > (4 if k == 702 else 6):
                m[k] += g.length
                pes.setdefault(k, []).append(shapely.buffer(g, w / 2, cap_style="square", join_style="round", quad_segs=4))
    print("chodníky %.0f m, mlat %.0f m, pěšiny %.0f m" % (m[702], m[798], m[799]))
    pes = {k: shapely.union_all(np.array(v, object), grid_size=.01) for k, v in pes.items()}
    tvrde = shapely.union_all(T, grid_size=.01)
    nove = [("dum", 601, g) for d in ND for g in casti(shapely.difference(d["p"], shapely.union_all(T[(np.isin(D[tv], ("dum", "stavba", "trat"))) & shapely.intersects(T, d["p"])]), grid_size=.005))]
    hot = shapely.union_all([tvrde, dum])
    for d, k, g in [("vozovka", 701, nv), ("parkoviste", 704, np_), ("chodnik", 702, pes.get(702)), ("chodnik", 798, pes.get(798)), ("chodnik", 799, pes.get(799))]:
        if g is None or g.is_empty:
            continue
        x = shapely.difference(g, hot, grid_size=.005)
        x = shapely.buffer(shapely.buffer(x, -.12, join_style="mitre"), .12, join_style="mitre")   # vlasové třísky podél starých hran pryč
        x = shapely.difference(x, hot, grid_size=.005)
        L = casti(x, 1.2)
        nove += [(d, k, q) for q in L]
        hot = shapely.union_all([hot, shapely.union_all(np.array(L, object))]) if L else hot
        print("   %-10s %d: %d ploch, %.0f m2" % (d, k, len(L), sum(q.area for q in L)))
    # 3) zbytek zón: trávník nebo dlažba podle mapy a snímku
    for z in zony:
        G = casti(shapely.difference(z, hot, grid_size=.005), .3)
        zel = zelen_ze_snimku(G)
        nove += [("trava", 400, g) if v or g.area > 1500 else ("chodnik", 702, g) for g, v in zip(G, zel)]
        print("   zbytek zóny: tráva %.0f m2, zpevněno %.0f m2" % (sum(g.area for g, v in zip(G, zel) if v), sum(g.area for g, v in zip(G, zel) if not v)))
    # pole uvnitř nové čtvrti je trávník, kolem rozestavěných domů hlína
    nd = shapely.union_all(np.array([shapely.buffer(d["p"], 17) for d in ND if d["druh"] in ("byty", "obchod", "skola") and not d["stavba"]], object))
    st = shapely.union_all(np.array([shapely.buffer(d["p"], 14) for d in ND if d["stavba"]], object))
    P0 = [q for q in S if q[0] == "pole" or q[0] == "trava" and q[2].intersects(st)]
    S = [q for q in S if not (q[0] == "pole" or q[0] == "trava" and q[2].intersects(st))]
    okoli = shapely.buffer(shapely.buffer(shapely.union_all([nd, shapely.intersection(shapely.buffer(nv, 6), shapely.buffer(nd, 30))]), 12), -12)
    okoli = shapely.difference(okoli, st)
    for d, k, p in P0:
        if d == "pole":
            S += [("trava", 400, q) for q in casti(shapely.intersection(p, okoli, grid_size=.005), .3)]
            p = shapely.difference(p, okoli, grid_size=.005)
        S += [("trava", 797, q) for q in casti(shapely.intersection(p, st, grid_size=.005), .3)]
        S += [(d, k, q) for q in casti(shapely.difference(p, st, grid_size=.005), .3)]
    # 4) měkké plochy pod novými věcmi vyříznout; domy vyříznout i z tvrdých
    P = np.array([q[2] for q in nove], object)
    td = STRtree(P)
    je_dum = np.array([q[0] == "dum" for q in nove])
    out = []
    for d, k, p in S:
        j = td.query(p, predicate="intersects")
        if d not in ("trava", "les", "pole"):
            j = j[je_dum[j]] if d not in ("dum", "stavba", "trat", "zeleznice") else j[:0]
        j = j[shapely.area(shapely.intersection(P[j], p)) > .02] if len(j) else j
        if not len(j):
            out.append((d, k, p))
            continue
        out += [(d, k, q) for q in casti(shapely.difference(p, shapely.union_all(P[j]), grid_size=.005), .25)]
    return out + nove


if __name__ == "__main__":
    S = dopln(vystup("plochy0.pkl"))
    print(len(S), collections.Counter(s[0] for s in S))
    uloz("plochy0_nove.pkl", S)
