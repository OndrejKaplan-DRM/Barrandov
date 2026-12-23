"""Stavby, které nemá model města ani technická mapa (nebo z nich mají jen část): nové rodinné domy, křídlo statku, pavilony, skleníky.

najdi() je hledá samo: rovná hmota nad zemí, na které nestojí žádný dům modelu. Stromy v zákrytu, haldy na stavbách a zem filmových kulis
vypadají ve výškách podobně, proto se staví jen místa z MISTA, prohlédnutá na snímku 5 cm (2026-12-23, 286 kandidátů).
"""
import cv2
import numpy as np
import shapely

from hmoty import K, _plny, hmoty, maska, obrys, okno, sklon, smer, srovnej
from spolecne import X0, X1, Z0

# obrysy odečtené na snímku 5 cm: (druh, rohy); P = plochá střecha, S = tvar střechy určí měření
OBRYSY = (("P", ((-409.9, 382.4), (-401.6, 378.3), (-393.2, 396.), (-402.3, 400.1))), ("P", ((-425.1, 393.1), (-412.4, 388.3), (-406.9, 399.), (-416.8, 403.3), (-419.4, 398.1), (-422.9, 399.6))),
          ("P", ((-415.7, 384.), (-410.7, 381.7), (-409.9, 384.6), (-412.9, 385.4), (-412.6, 387.4), (-415.4, 387.8))), ("P", ((-411.3, 390.3), (-406.6, 388.7), (-405.1, 393.4), (-408.2, 394.9))),
          ("P", ((-422.9, 399.6), (-419.4, 398.1), (-416.9, 403.4), (-420.4, 404.6))),
          ("S", ((1119.1, 802.8), (1130.3, 804.2), (1128., 831.2), (1116.3, 829.1))), ("P", ((1113.5, 802.4), (1117.8, 802.8), (1116.8, 812.2), (1112.5, 811.8))),
          ("P", ((488.6, -857.2), (519.2, -863.9), (520.4, -857.8), (513.2, -855.9), (508.2, -854.6), (495.2, -852.6), (489.8, -850.4))),
          ("P", ((-1935.5, -514.8), (-1922.2, -516.9), (-1920.8, -508.4), (-1922.4, -506.3), (-1933., -504.4))), ("P", ((-1930., -504.9), (-1922.4, -506.3), (-1921.8, -504.2), (-1928.8, -500.7))),
          ("P", ((-1928.1, -500.7), (-1915.9, -503.5), (-1913.5, -496.7), (-1926.7, -494.1))),
          ("S", ((-1951.9, -800.1), (-1939.9, -795.8), (-1944.7, -781.9), (-1956.9, -786.4))), ("P", ((-1941.7, -790.7), (-1939.3, -790.), (-1942.8, -783.5), (-1944.5, -784.5))),
          ("P", ((-143.95, 266.7), (-146.7, 268.4), (-148.8, 270.5), (-150.2, 272.9), (-150.7, 276.1), (-150.2, 279.3), (-148.8, 282.5), (-146.7, 285.7), (-144.4, 288.5), (-138.2, 285.), (-140.1, 283.),
                 (-141.9, 280.1), (-143.2, 277.5), (-143.3, 275.3), (-142.4, 273.7), (-140.6, 272.7))),
          ("S", ((-477.6, 366.), (-463.4, 359.1), (-460.3, 366.9), (-474.5, 373.9))), ("S", ((-709.9, -337.1), (-699.2, -331.3), (-704.8, -319.6), (-715.6, -325.4))),
          ("P", ((6.3, -118.3), (25.6, -111.4), (23.4, -105.6), (5., -111.9))), ("S", ((-1064.5, 1098.7), (-1057., 1095.6), (-1053.9, 1102.5), (-1062., 1104.4))),
          ("P", ((878.6, -932.4), (883.6, -934.3), (885.1, -930.8), (887.2, -922.), (881., -921.))), ("P", ((-1044.4, 816.6), (-1034.7, 812.7), (-1031.7, 818.4), (-1041.5, 823.5))),
          ("P", ((642.2, 390.4), (648.6, 385.), (654.7, 391.8), (648.6, 397.8))), ("P", ((640.6, 386.8), (645., 382.9), (646.4, 384.4), (642., 388.2))),
          ("S", ((-2011.9, -570.9), (-2005.2, -572.5), (-2003.9, -566.7), (-2010.6, -565.2))), ("S", ((-981.8, 1048.3), (-975.9, 1046.), (-973.5, 1051.8), (-979.4, 1054.3))),
          ("S", ((850.1, -463.3), (857.7, -459.7), (855.2, -454.4), (847., -456.6))), ("P", ((-543.4, 403.), (-534.7, 404.1), (-535.3, 412.), (-544.7, 410.5))),
          ("S", ((-1625.1, 675.4), (-1620.6, 675.8), (-1620.4, 678.1), (-1618.7, 678.2), (-1619., 682.7), (-1624.3, 682.2))), ("P", ((-1320.7, 1092.7), (-1316.1, 1090.5), (-1313.7, 1096.3), (-1318.2, 1098.3))),
          ("P", ((-1828.4, -608.), (-1824.2, -606.3), (-1825.3, -601.8), (-1828.7, -603.8))), ("P", ((-1824., -606.8), (-1820.2, -605.6), (-1822., -599.6), (-1825.3, -600.9))),
          ("P", ((973.6, -518.2), (981.9, -517.6), (981.5, -513.6), (976.5, -510.2), (973.1, -510.4))), ("P", ((1199.3, 903.4), (1205.5, 903.1), (1205.9, 915.5), (1199.6, 915.7))),
          ("P", ((685.9, -27.3), (695.7, -21.9), (693.5, -16.9), (685.4, -20.5), (682.6, -22.))))
# sousední čtvrti, kde snímek 5 cm není: obrys najde měření kolem těchto bodů
MISTA = ((1393.5, -698.), (1870.2, 463.1), (1901., 470.8), (1890.7, 467.9), (1931.8, 442.4), (1921.8, 438.8), (1942.2, 443.8), (1771.7, 1182.1), (1802.8, 1176.1), (1782.8, 1144.1),
         (1794., 1206.9), (1289.7, 843.3), (1734.5, -944.6), (1826., 569.8), (2056.3, -747.9), (2353.4, 475.9), (2371.5, 410.7))

def stojici(P, a, b, c, d, o=.4):
    """Maska toho, co už v modelu stojí."""
    m = np.zeros((d - b, c - a), np.uint8)
    for p in P:
        m |= maska(p.buffer(o), a, b, c, d).astype(np.uint8)
    return m > 0


def najdi(H, T, stoji, zelen=None, mez=20.):
    """Kandidáti: [(plocha m², x, z, výška nad zemí)] rovných hmot, které nestojí na žádném domě modelu. stoji a zelen jsou masky celé oblasti."""
    C = H - T
    g = lambda k: cv2.filter2D(C, -1, k)
    y, x = np.mgrid[-2:3, -2:3].astype(np.float32)
    j = np.ones((5, 5), np.float32) / 25
    m, u, v = g(j), g(x / 50), g(y / 50)
    od = np.sqrt(np.maximum(cv2.filter2D(C * C, -1, j) - m * m - 2 * (u * u + v * v), 0))
    A = (m > 2.1) & (od < .22) & ~stoji
    if zelen is not None:
        A &= ~zelen
    A = cv2.morphologyEx(cv2.morphologyEx(A.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    _, _, st, c = cv2.connectedComponentsWithStats(A, connectivity=4)
    return sorted(((s[4] * K * K, X0 + q[0] * K, Z0 + q[1] * K, float(m[int(q[1]), int(q[0])])) for s, q in zip(st[1:], c[1:]) if s[4] * K * K >= mez), reverse=True)


def postav(H, T, stoji, zdroj):
    """Hmoty pro domy_dnes.pkl a pořadí starých staveb, na jejichž místě stojí nové. stoji = obrysy domů, které v modelu jsou;
    zdroj = první volné (záporné) číslo domu."""
    S = shapely.STRtree(np.array(stoji, object))
    out, stare = [], set()

    def pridej(q, plocha):
        nonlocal zdroj
        a, b, c, d = okno(q)
        h, t = H[b:d, a:c], T[b:d, a:c]
        m = cv2.erode(maska(q, a, b, c, d).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        m = m if m.sum() > 12 else maska(q, a, b, c, d) > 0
        y0 = float(np.percentile(t[m], 10))
        Q = [] if plocha else hmoty(h, t, q, a, b, c, d)
        Q = [o for o in Q if o["y"] - y0 > 1.8] or [dict(p=q, y=max(float(np.percentile(h[m], 65)), y0 + 2.4), druh="plocha")]
        out.extend(dict(o, zdroj=zdroj, zem=y0, patro=i) for i, o in enumerate(Q))
        zdroj -= 1

    def volne(q):
        J = np.array([j for j in S.query(q) if j not in stare], int)
        if len(J):
            q = shapely.difference(q, shapely.union_all(S.geometries[J]).buffer(.02))
        return max((g for g in shapely.get_parts(q) if g.geom_type == "Polygon"), key=lambda g: g.area, default=None)

    for druh, r in OBRYSY:
        q = shapely.Polygon(r).buffer(0)
        J = S.query(q)
        J = J[shapely.area(shapely.intersection(S.geometries[J], q)) > .6 * shapely.area(S.geometries[J])] if len(J) else J
        if shapely.area(S.geometries[J]).sum() < .6 * q.area:      # stará chata uvnitř půdorysu nového domu
            stare.update(J.tolist())
        p = volne(q)
        if p is not None and p.area > .3 * q.area:
            pridej(q if p.area > .93 * q.area else p, druh == "P")
    for x, z in MISTA:
        p0 = shapely.Point(x, z)
        a, b, c, d = okno(p0.buffer(34))
        h, t = H[b:d, a:c], T[b:d, a:c]
        od, _ = sklon(h)
        J = S.query(p0.buffer(60))
        r = ((h - t > 1.9) & (od < .4) & ~stojici(S.geometries[J], a, b, c, d)).astype(np.uint8)
        r = cv2.morphologyEx(cv2.morphologyEx(r, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        n, L, st, _ = cv2.connectedComponentsWithStats(r, connectivity=4)
        if n < 2:
            continue
        i, j = int((x - X0) / K) - a, int((z - Z0) / K) - b
        k = L[max(0, j - 3):j + 4, max(0, i - 3):i + 4]
        k = np.bincount(k[k > 0], minlength=n)
        if not k.any():
            continue
        r = cv2.morphologyEx((L == k.argmax()).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        q = max(obrys(cv2.resize(r, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), a, b), key=lambda g: g.area, default=None)
        if q is None or q.area < 14:
            continue
        q = shapely.Polygon(q.buffer(-1.1).buffer(1.1).exterior) if q.buffer(-1.1).geom_type == "Polygon" else q
        q = srovnej(q, smer(q), kratka=1.8)
        if _plny(q) > .70:
            q = q.minimum_rotated_rectangle
        q = volne(q)
        if q is None or q.area < 12 or q.bounds[2] > X1 - 3 or any(shapely.intersection(q, o["p"]).area > 4 for o in out):
            continue
        pridej(q, False)
    return out, sorted(stare)


# prohlédnuto na snímku: terasy atriových domů s pergolami a přístavba (mají hmotu, i když je povrch hrbolatý) a naopak dvorky, kde měření vidí koruny
TERASY = ((-857, 446), (-900, 452), (-941, 457), (-816, 441), (-851, 504), (-855, 476), (-856, 461), (-853, 490), (-935, 515), (1143, 402))
DVORKY = ((-1531, 647), (1031, -435))


def povrch_dvora(g):
    """(Trávník, nebo dlažba podle osluněné části dvora; podíl zeleně) na snímku 5 cm."""
    from znaceni5 import orto5
    a = g.bounds
    n = int(max(a[2] - a[0], a[3] - a[1]) * 20) + 1
    im = orto5(a[0], a[1], n).astype(np.float32)
    m = np.zeros((n, n), np.uint8)
    cv2.fillPoly(m, [((np.asarray(g.exterior.coords) - a[:2]) * 20).round().astype(np.int32)], 1)
    v = im[m > 0]
    v = v[v.sum(1) > 30]
    if len(v) < 40:
        return "trava", 0.
    zel = float(((v[:, 1] > v[:, 0] * 1.07) & (v[:, 1] > v[:, 2] * 1.0)).mean())
    s = v.max(1)
    b, z, r = np.median(v[s >= np.median(s)], 0)
    return "trava" if z > b * 1.07 and z > r * .97 or r > b * 1.24 else "zpevnena", zel


def zbytky(H, T, stoji, S0, zdroj, paluby=()):
    """Půdorysy z mapy, na kterých v modelu nic nestojí: co je nad zemí, dostane hmotu (terasy atriových domů, přístavby), co je při zemi, je dvůr.

    Vrací (hmoty, nová skladba povrchu). paluby = dvory na garážích, výšku jim dává uzly/resic.py, tady jen povrch."""
    S = shapely.STRtree(np.array(stoji, object))
    pal = shapely.union_all(np.array(paluby, object)) if len(paluby) else shapely.Polygon()
    out, nove, pocet = [], [], dict(hmot=0, dvorů=0)
    for k, kod, p in S0:
        if k != "dum" or p.area < 15 or p.bounds[0] < X0 + 4 or p.bounds[2] > X1 - 4:
            nove.append((k, kod, p))
            continue
        j = S.query(p, predicate="intersects")
        r = shapely.difference(p, shapely.union_all(S.geometries[j]).buffer(.35)) if len(j) else p
        zem = []
        for g in shapely.get_parts(r.buffer(-.8).buffer(.8, join_style="mitre")):
            if g.geom_type != "Polygon" or g.area < 12 or g.buffer(-1.2).area < 3 or not len(j) and g.area > .8 * p.area:
                continue                                 # samostatný dům bez modelu postaví budovy.py
            a, b, c, d = okno(g)
            h, t = H[b:d, a:c], T[b:d, a:c]
            m = maska(g, a, b, c, d) > 0
            if m.sum() < 30:
                continue
            v = float(np.median((h - t)[m]))
            zel, sp = povrch_dvora(g)[1], np.ptp(np.percentile((h - t)[m], (15, 85)))
            blizko = lambda M: any(g.distance(shapely.Point(q)) < 2. for q in M)
            ter = blizko(TERASY)
            strom = not ter and (blizko(DVORKY) or zel > .38 and sp > 1.2 or np.median(sklon(h)[0][m]) > .33)     # koruna v atriu, ne přístavba
            if shapely.intersection(g, pal).area > .5 * g.area or v < 1.1 and not ter or strom:
                zem.append(g)
                continue
            y0 = float(np.percentile(t[m], 10))
            if ter:                                      # podlaha terasy: nejčastější výška mezi 2 a 5,5 m
                w = h[m][((h - t)[m] > 2.) & ((h - t)[m] < 5.5)]
                h = np.full_like(h, float(np.percentile(w, 40)) if len(w) > 10 else y0 + 3.2)
            Q = hmoty(h, t, g, a, b, c, d) if not ter and g.area > 45 and np.ptp(np.percentile(h[m], (12, 88))) > 1.2 else []
            Q = [q for q in Q if q["y"] - y0 > 1.8] or [dict(p=shapely.Polygon(g.exterior), y=float(np.percentile(h[m], 50)), druh="plocha")]
            out += [dict(q, zdroj=zdroj, zem=y0, patro=i) for i, q in enumerate(Q)]
            zdroj -= 1
            pocet["hmot"] += 1
        if zem:
            pocet["dvorů"] += len(zem)
            nove += [(k, kod, g) for g in shapely.get_parts(shapely.difference(p, shapely.union_all(zem))) if g.geom_type == "Polygon" and g.area > .02]
            nove += [(u, 401 if u == "trava" else 603, g) for g in zem for u in [povrch_dvora(g)[0]]]
        else:
            nove.append((k, kod, p))
    print("půdorysy bez hmoty:", pocet, "%.0f m2 hmot" % sum(q["p"].area for q in out), flush=True)
    return out, nove
