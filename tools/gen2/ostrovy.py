"""Zelené ostrůvky ve vozovce a nezpevněné cesty, které technická mapa nezná → ostrovy.pkl {ostrovy: [(druh, Polygon)], hlina: [index barvy…]}.

Nové křižovatky a vjezdy bývají v mapě jedna plocha asfaltu a do vozovky se počítají i trávníky u vjezdů. Na snímku 5 cm je trávník souvislá zelená
nebo hnědá plocha ve výšce země (aspoň 8 m² a metr široká); koruny stromů a auta vyřadí výškový model, stín nic nedokazuje. Mezera do čtyř metrů mezi
dvěma ostrůvky je dlážděný průchod pro chodce.
Když je hnědá celá cesta, není to ostrůvek, ale cesta bez asfaltu.
"""
import os
import sys

import cv2
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import Polygon

import znaceni5 as Z5
from spolecne import DATA, OUT, X0, Z0, Z1, uloz, vystup

K, D = .2, 1024
SILNICE = ("vozovka", "parkoviste")


def klic(p):
    return round(p.centroid.x, 1), round(p.centroid.y, 1), round(p.area)


def dvur(s):
    """Velký zpevněný dvůr: uvnitř bývají trávníky, které mapa nerozlišuje."""
    return s[0] == "zpevnena" and s[1] in (1001, 1003) and s[2].area > 350


def dilek(a, m):
    """Zelená bez pochyb, slabá zelená a asfalt; barva se porovnává s asfaltem v okolí 10 m (snímek má každý den jiný odstín). m = maska vozovky."""
    f = cv2.resize(a, (D, D), interpolation=cv2.INTER_AREA)
    L = cv2.cvtColor(cv2.medianBlur(f, 3), cv2.COLOR_BGR2LAB).astype(np.float32)
    l, u, v = L[..., 0] / 2.55, L[..., 1] - 128, L[..., 2] - 128
    g = lambda q, s: cv2.GaussianBlur(q.astype(np.float32), (0, 0), s / K)
    s_ = cv2.blur(l, (5, 5))
    hrube = np.sqrt(np.maximum(cv2.blur(l * l, (5, 5)) - s_ * s_, 0))
    r = (m > 0) & (v < 7.5) & (np.abs(u) < 3) & (l > 45)
    w = g(r, 8.) + 1e-3
    dv, dl = v - (g(np.where(r, v, 0), 8.) + 4e-3) / w, l - (g(np.where(r, l, 0), 8.) + .06) / w
    znam = w > .03                                       # poblíž je osvětlený asfalt na srovnání
    zelen = (l > 31) & ((u < -2.4) & (v > 6.5) | (v > 11.5) & (l < 60) & (u < 7.5) | znam & (dv > 5.) & (dl < 1) & (dl > -26) & (hrube > 1.3) & (u < 4))
    slabe = (l > 31) & (l < 67) & (u < 7.5) & ((v > 8.8) | (u < -2) & (v > 5.5) | znam & (dv > 3.6) & (dl < 2) & (dl > -26))
    seda = (l > 38) & (np.abs(u) < 3) & np.where(znam, dv < 2.8, v < 8.)
    return [g(q, .45) for q in (zelen, slabe, seda)]


def main():
    S = vystup("plochy0.pkl")
    P = np.array([s[2] for s in S if s[0] in SILNICE and s[1] not in (797, 798, 799) and s[2].area > 60 or dvur(s)], object)
    dvory_ = {klic(s[2]) for s in S if dvur(s)}
    t = STRtree(P)
    from domy_dnes import povrch
    V = np.subtract(*povrch())                           # výška povrchu nad zemí po půl metru
    A = shapely.union_all(P, grid_size=.01).buffer(-.45)
    kusy = shapely.get_parts(A)
    tk = STRtree(kusy)
    i0, i1 = 0, int((1240 - Z5.X05) // 204.8)
    j0, j1 = int((Z0 - Z5.Z05) // 204.8), int((Z1 - Z5.Z05) // 204.8)
    G = np.zeros(((j1 - j0 + 1) * D, (i1 - i0 + 1) * D), np.uint8)
    roh = np.array([Z5.X05 + i0 * 204.8, Z5.Z05 + j0 * 204.8])
    for j in range(j0, j1 + 1):
        for i in range(i0, i1 + 1):
            x, z = Z5.X05 + i * 204.8, Z5.Z05 + j * 204.8
            q = tk.query(shapely.box(x, z, x + 204.8, z + 204.8), predicate="intersects")
            if not len(q):
                continue
            a = cv2.imread(DATA + "orto5/d_%d_%d.jpg" % (i, j))
            if a is None:
                continue
            m = np.zeros((D, D), np.uint8)
            for p in shapely.get_parts(shapely.intersection(kusy[q], shapely.box(x - 1, z - 1, x + 206, z + 206))):
                if p.geom_type == "Polygon" and not p.is_empty:
                    cv2.fillPoly(m, [np.round((np.asarray(c.coords) - (x, z)) / K * 16 - 8).astype(np.int32) for c in (p.exterior, *p.interiors)], 1, 8, 4)
            W = dilek(a, m)
            X, Y = np.meshgrid(((x + (np.arange(D) + .5) * K - X0) * 2).astype(np.float32) - .5, ((z + (np.arange(D) + .5) * K - Z0) * 2).astype(np.float32) - .5)
            m[cv2.remap(V, X, Y, cv2.INTER_LINEAR, borderValue=9) > .55] = 0           # koruna nebo auto, ne zem
            g, sl, se = W
            G[(j - j0) * D:(j - j0 + 1) * D, (i - i0) * D:(i - i0 + 1) * D] = np.where(m == 0, 0, np.where((g > .55) & (g > 1.6 * se), 3, np.where((sl > .5) & (sl > 1.1 * se), 2, 1)))
    el = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(r / K)) + 1,) * 2)
    Z = cv2.morphologyEx(cv2.morphologyEx((G >= 2).astype(np.uint8), cv2.MORPH_CLOSE, el(.4)), cv2.MORPH_OPEN, el(.5))
    del V
    H, st = cv2.findContours(Z, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    del Z
    dira = {}
    for y in range(len(H)):
        if st[0][y][3] >= 0 and len(H[y]) > 20:
            dira.setdefault(st[0][y][3], []).append(y)
    o = []
    for k, h in enumerate(H):
        if st[0][k][3] >= 0 or len(h) < 14 or cv2.contourArea(h) * K * K < 7:
            continue
        x, y, w, v = cv2.boundingRect(h)
        m = np.zeros((v, w), np.uint8)
        cv2.fillPoly(m, [h - (x, y)] + [H[q] - (x, y) for q in dira.get(k, ())], 1)
        n = int(((G[y:y + v, x:x + w] == 3) & (m > 0)).sum())
        if n * K * K > 6 and n > .22 * m.sum():              # aspoň pětina plochy je zelená bez pochyb
            o.append(Polygon(h[:, 0] * K + roh + K / 2, [H[q][:, 0] * K + roh + K / 2 for q in dira.get(k, ())]).buffer(0))
    del G
    # cesta, která je hnědá skoro celá, nemá asfalt
    o = np.array(o, object)
    to = STRtree(o)
    from povrchy import osm_cesty
    cesty = osm_cesty()[0]
    tc = STRtree(cesty)
    hlina, zelene, pryc = [], [], set()
    for i, p in enumerate(P):
        q = to.query(p, predicate="intersects")
        if len(q):
            a = shapely.area(shapely.intersection(o[q], p)).sum()
            if a > (.42 if klic(p) not in dvory_ else .8) * max(p.buffer(-.45).area, 1):
                pryc |= set(q.tolist())
                r = np.asarray(p.minimum_rotated_rectangle.exterior.coords)
                delka = max(np.hypot(*(r[1] - r[0])), np.hypot(*(r[2] - r[1])))
                c = tc.query(p, predicate="intersects")
                vede = shapely.length(shapely.intersection(cesty[c], p)).sum() if len(c) else 0
                (hlina if vede > .5 * delka else zelene).append(p)        # vede tudy cesta z mapy: polní cesta, jinak pás trávníku
    ost = [g for i, g in enumerate(o) if i not in pryc]
    # obrubník je rovný nebo v oblouku, ne zubatý: hrubé zjednodušení a zaoblené rohy
    ost = [q for g in ost for q in shapely.get_parts(g.buffer(.6).buffer(-1.2).buffer(.6).simplify(.42).buffer(-.45).buffer(.9).buffer(-.45).simplify(.03)) if q.geom_type == "Polygon" and q.area > 8]
    pas = shapely.difference(shapely.union_all(P, grid_size=.01), A)           # proužek u kraje, který se neměřil: trávník sahá až k hraně
    shapely.prepare(pas)
    cele = shapely.union_all(P, grid_size=.01)
    shapely.prepare(cele)
    m = dict(join_style="mitre", mitre_limit=2.)
    dobre = [q for g in ost for q in shapely.get_parts(shapely.intersection(shapely.union(g, shapely.intersection(g.buffer(.95), pas)).buffer(.4, **m).buffer(-.6, **m).buffer(.2, **m), cele))
             if q.geom_type == "Polygon" and q.area > 8]
    D_ = STRtree(dobre)
    pruchody = []
    for a, g in enumerate(dobre):
        for b in D_.query(g, predicate="dwithin", distance=4.2):
            if b > a:
                c = shapely.intersection(shapely.union(g, dobre[b]).buffer(2.3).buffer(-2.3), shapely.union_all(P[t.query(g, predicate="intersects")]))
                c = shapely.difference(c, shapely.union_all(dobre))
                pruchody += [q for q in shapely.get_parts(c) if q.geom_type == "Polygon" and 3 < q.area < 60]
    out = [("trava", g) for g in dobre] + [("chodnik", g) for g in pruchody]
    uloz("ostrovy.pkl", dict(ostrovy=out, hlina=hlina, zelene=zelene))
    print("trávníků ve vozovce", len(dobre), "%.0f m2" % sum(g.area for g in dobre), "průchodů", len(pruchody), "cest bez asfaltu", len(hlina), "%.0f m2" % sum(g.area for g in hlina),
          "zelených pásů", len(zelene), "%.0f m2" % sum(g.area for g in zelene))


KOD, KOD_HLINA = 795, 799


# ochranné ostrůvky přechodů, které technická mapa nezná: odečteno ze snímku 5 cm (střed výřezu + posun v metrech)
RUCNE = [("zpevnena", (-769, 413), [(-1.4, -4.4), (1.1, -4.4), (1.1, -1.9), (-1.45, -1.85)]),
         ("zpevnena", (-769, 413), [(-.6, 2.4), (1.75, 2.1), (2.05, 4.7), (-.3, 5.)]),
         ("zpevnena", (-1617, 903), [(-5.1, -2.5), (-2.4, .8), (.7, 3.6), (.8, 4.5), (-.3, 5.5), (-1.5, 5.2), (-4., 2.6), (-7., .2), (-8., -1.6)]),
         ("zpevnena", (-1617, 903), [(.5, -9.5), (4.6, -9.5), (4.7, -4.2), (5.6, 1.1), (5.2, 1.7), (.9, -3.), (-.8, -7.)]),
         ("zpevnena", (-725, 664), [(-4.2, 1.5), (-3.1, 1.4), (-3., 3.3), (-4.1, 3.4)]),
         ("zpevnena", (-725, 664), [(.4, 1.5), (2.3, 1.7), (2.5, 2.7), (.6, 3.)])]


# Ostrůvky a záhony, které technická mapa zná, ale třídění podle barvy je zalilo asfaltem (hlína v dubnu je šedohnědá jako vozovka).
# Trávníky do 90 m2 obklopené parkovištěm nebo ulicí jsou podle snímku skutečné (47 z 53), takže se vracejí všechny kromě vyjmenovaných.
NEVRACET = ((294, -370), (296, -368), (303, -376), (191, -458))           # stojí na nich kontejnery, asfaltový dvůr
VRATIT = (("zpevnena", 401, -89), ("zpevnena", 419, -66), ("zpevnena", -1595, 938), ("zpevnena", -1578, 955), ("zpevnena", -1570, 948), ("zpevnena", -1586, 930),
          ("zpevnena", -690, 670), ("zpevnena", -708, 672), ("trava", 975, 254), ("trava", 685, 153), ("trava", 1178, -525))    # stojí na nich semafor nebo lampa, je vidět obrubník


def zpet(S):
    """Prvky technické mapy, které se mají do vozovky vrátit: [(druh, Polygon)]."""
    T = [t for t in vystup("plochy_tm.pkl") if t[2].area < 420]
    G = np.array([t[2] for t in T], object)
    P = np.array([s[2] for s in S if s[0] in SILNICE], object)
    t = STRtree(P)
    o = []
    for (d, _, g, *_), a in zip(T, shapely.area(G)):
        c = g.representative_point()
        jm = next((k for k, x, z in VRATIT if np.hypot(g.centroid.x - x, g.centroid.y - z) < 4), None)
        if jm is None and (d != "trava" or not 1.2 < a < 90 or any(abs(c.x - x) < 2 and abs(c.y - z) < 2 for x, z in NEVRACET)):
            continue
        i = t.query(g, predicate="intersects")
        if len(i) and shapely.area(shapely.intersection(P[i], g)).sum() > .6 * a:
            o.append((jm or "trava", g))
    return o


def rucne():
    return [(d, shapely.Polygon(np.array(c, float) + s).buffer(-.3).buffer(.3, quad_segs=4)) for d, s, c in RUCNE]


def dorovnej(S):
    """Kraj vozovky aspoň za bílou čáru (bile_kraje.py): proužky trávy, které na ní leží, jsou asfalt."""
    K = np.array(vystup("kraje.pkl") if os.path.exists(OUT + "kraje.pkl") else [], object)
    if not len(K):
        return S
    t, o = STRtree(K), []
    for d, k, p in S:
        j = t.query(p, predicate="intersects") if d in ("trava", "pole") else ()
        if not len(j):
            o.append((d, k, p))
            continue
        X = shapely.union_all(K[j])
        o += [(d, k, x) for x in shapely.get_parts(shapely.difference(p, X, grid_size=.005)) if x.geom_type == "Polygon" and x.area > .3]
        o += [("vozovka", 701, x) for x in shapely.get_parts(shapely.intersection(p, X, grid_size=.005)) if x.geom_type == "Polygon" and x.area > .02]
    return o


def prouzky(S):
    """Trávník užší než 64 cm sevřený vozovkou není trávník: zbytek po posunu kraje nebo spára v mapě. Patří k vozovce (jamky stromů zůstanou)."""
    V = np.array([p for d, _, p in S if d in SILNICE], object)
    t, o, n = STRtree(V), [], 0
    for d, k, p in S:
        if d != "trava" or p.area < .3 or not len(t.query(p, predicate="dwithin", distance=.02)):
            o.append((d, k, p))
            continue
        j = p.buffer(-.32, join_style="mitre")
        u = p if j.is_empty else shapely.difference(p, j.buffer(.36, join_style="mitre"))
        X = []
        for g in shapely.get_parts(u):
            if g.geom_type != "Polygon" or g.area < .3 or g.length ** 2 < 24 * g.area:      # krátké a široké kusy jsou jamky stromů
                continue
            q = t.query(g, predicate="dwithin", distance=.03)
            if len(q) and shapely.intersection(g.exterior, shapely.union_all(V[q]).buffer(.03)).length > .62 * g.length:
                X.append(g)
        if not X:
            o.append((d, k, p))
            continue
        n += len(X)
        zb = shapely.difference(p, shapely.union_all(X), grid_size=.005)
        o += [(d, k, x) for x in shapely.get_parts(zb) if x.geom_type == "Polygon" and x.area > .05] + [("vozovka", 701, x) for x in X]
    print("proužků trávy ve vozovce", n)
    return o


def pridej(S):
    """Vloží ostrůvky a průchody do vozovky v pohledu shora; cesty bez asfaltu dostanou kód hliněné pěšiny."""
    S = dorovnej(S)
    O = vystup("ostrovy.pkl")
    R = rucne() + zpet(S)
    print("ostrůvků a záhonů z technické mapy vráceno", len(R) - len(RUCNE), "%.0f m2" % sum(g.area for _, g in R))
    volne = shapely.union_all([g for _, g in R]).buffer(.3)
    vse = [(k, g) for k, g in O["ostrovy"] if not g.intersects(volne)] + R
    P = np.array([g for _, g in vse], object)
    d = [k for k, _ in vse]
    t = STRtree(P)
    hl, ze = {klic(p) for p in O["hlina"]}, {klic(p) for p in O["zelene"]}
    o = []
    for q in S:
        k, kod, p = q
        if (k in SILNICE and kod not in (797, 798, 799) or dvur(q)) and klic(p) in hl | ze:
            o.append((k, KOD_HLINA, p) if klic(p) in hl else ("trava", KOD, p))
            continue
        j = t.query(p, predicate="intersects") if k in SILNICE or dvur(q) else ()
        if not len(j):
            o.append(q)
            continue
        for i in j:
            o += [(d[i], KOD, x) for x in shapely.get_parts(shapely.intersection(p, P[i], grid_size=.005)) if x.geom_type == "Polygon" and x.area > .05]
        o += [(k, kod, x) for x in shapely.get_parts(shapely.difference(p, shapely.union_all(P[j]), grid_size=.005)) if x.geom_type == "Polygon" and x.area > .05]
    return o


if __name__ == "__main__":
    sys.exit(main())
