"""Místa, kde je technická mapa zastaralá nebo příliš hrubá: plochy překreslené ručně podle snímku 5 cm z března 2025.

MISTA: každé místo je seznam (druh, kód, obrys) v pořadí, v jakém se plochy kladou na sebe; pozdější překryje dřívější. Vyřezává se ze zpevněných ploch
a zeleně, domy, trať a voda zůstávají. PREVED mění druh celé plochy, ve které leží bod; PRSTENCE dělá z kruhového ostrova dlážděný prstenec s trávníkem.
"""
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import Point, Polygon

MENI = ("vozovka", "parkoviste", "chodnik", "zpevnena", "trava", "pole", "les", "hriste")

# křižovatka K Holyni × trať u zastávky Holyně: nová vozovka s ostrůvkem, slepý vjezd s přechodem, chodníky a stezka podél trati
VOZOVKA = [(-1559.1, 822), (-1558.3, 826.8), (-1557.3, 832.7), (-1555.4, 837.5), (-1555, 840.7), (-1555.1, 843.3), (-1556.5, 846), (-1558.9, 849.2), (-1562.6, 852.9),
           (-1567.4, 856.1), (-1572.2, 858.8), (-1577, 861.2), (-1577, 872.7), (-1565.2, 867.5), (-1555.6, 863.2), (-1548.2, 859.9), (-1545.5, 859), (-1542.2, 857),
           (-1540.2, 855.1), (-1539.1, 852.9), (-1538.3, 850.8), (-1538.2, 848.1), (-1538.9, 845.5), (-1540.7, 842.3), (-1542.9, 839.6), (-1545.5, 835.9), (-1548.2, 831.6),
           (-1550.1, 826.8), (-1551.1, 822)]
VJEZD = [(-1540.2, 841.6), (-1537, 841.7), (-1534.9, 840.7), (-1531.5, 839.3), (-1521.9, 834), (-1519.3, 838.5), (-1516.9, 842), (-1524.3, 846.3), (-1534.4, 853.2),
         (-1537.9, 855.2), (-1537, 851.2), (-1536.8, 848.6), (-1537.4, 846), (-1538.7, 843.4)]
OBRUBA = [(-1542.5, 839.6), (-1540.2, 841.6), (-1538.7, 843.4), (-1537.4, 846), (-1536.8, 848.6), (-1537, 851.2), (-1537.9, 855.2), (-1539.3, 854.4), (-1538.4, 851),
          (-1538.3, 848.1), (-1538.9, 845.5), (-1540.7, 842.3), (-1542.9, 839.6)]
CHODNIK_J = [(-1577, 872.7), (-1565.2, 867.5), (-1555.6, 863.2), (-1548.2, 859.9), (-1545.5, 859), (-1542, 857), (-1537.9, 855.2), (-1534.4, 853.2), (-1524.3, 846.3), (-1516.9, 842),
             (-1515.3, 844.4), (-1522.7, 848.9), (-1532.9, 855.8), (-1540.7, 859.6), (-1547, 862.6), (-1554.4, 865.9), (-1564, 870.2), (-1577, 875.8)]
STEZKA = [(-1542.6, 838.9), (-1538.6, 836.4), (-1536.6, 837.2), (-1535, 836.9), (-1528.1, 832.9), (-1514.2, 822.8), (-1506.2, 822), (-1521.7, 833.6), (-1531.5, 839.3), (-1534.9, 840.7),
          (-1537, 841.7), (-1540.2, 841.6)]
CHODNIK_S = [(-1550.6, 822), (-1548.9, 822), (-1548.4, 825.5), (-1546.6, 827.6), (-1543, 828), (-1541.4, 830.4), (-1546.3, 833), (-1547.6, 833.4), (-1548.2, 831.6), (-1550, 826.8)]
# smyčka Slivenec: příjezdové a odjezdové nástupiště ze světlé dlažby; pás podél nich je asfaltová obslužná cesta
NASTUP_P = [(-1846.5, 988), (-1864.9, 1012.4), (-1878, 1030), (-1887.2, 1043.6), (-1896, 1054.8), (-1898.1, 1058.5), (-1898.5, 1062.3), (-1898.4, 1066), (-1897.3, 1065.2),
            (-1892.3, 1057.7), (-1889.6, 1054.3), (-1887.2, 1052.1), (-1871.6, 1029.7), (-1847.9, 998), (-1845.2, 993.5), (-1842.5, 990.8)]
NASTUP_O = [(-1826, 1000), (-1822.4, 1000.4), (-1823.6, 1005.7), (-1824.4, 1011.1), (-1824.8, 1016), (-1824.9, 1026.5), (-1824.7, 1034), (-1824.5, 1042), (-1824, 1071.5),
            (-1823.8, 1074.7), (-1828.7, 1074.6), (-1828.8, 1071.7), (-1829.6, 1037.9), (-1829.2, 1034), (-1829.2, 1029.7), (-1829.1, 1020.1), (-1827.9, 1010), (-1827.3, 1003.9)]
MISTA = {
    "K Holyni": [("trava", 400, list(Polygon(CHODNIK_J + VJEZD + STEZKA).convex_hull.buffer(.5).exterior.coords)), ("chodnik", 702, CHODNIK_J), ("chodnik", 702, STEZKA),
                 ("chodnik", 702, CHODNIK_S), ("vozovka", 701, VOZOVKA), ("vozovka", 701, VJEZD), ("zpevnena", 1003, OBRUBA)],
    "Slivenec": [("zpevnena", 1003, NASTUP_P), ("zpevnena", 1003, NASTUP_O)],
}
BOURA = ((-1536, 856, "trava", 400), (-1558, 854.7, "vozovka", 701))      # stavby z mapy, které už nestojí
PREVED = ((-1822, 1066, "vozovka", 701), (-1882, 1031, "vozovka", 701), (-1135, 299, "trava", 401))
PRSTENCE = ((-1629, 892, 3.7),)


def casti(p):
    return [g for g in shapely.get_parts(p) if g.geom_type == "Polygon" and g.area > .05]


def poloz(S, druh, kod, P):
    """Položí plochu P na mozaiku S."""
    t = STRtree(np.array([s[2] for s in S], object))
    j = set(t.query(P, predicate="intersects").tolist())
    o, nove = [], []
    for i, s in enumerate(S):
        if i not in j or s[0] not in MENI:
            o.append(s)
            continue
        o += [(s[0], s[1], g) for g in casti(shapely.difference(s[2], P, grid_size=.005))]
        nove.append(shapely.intersection(s[2], P, grid_size=.005))
    return o + [(druh, kod, g) for g in casti(shapely.union_all(nove, grid_size=.005))]


def pridej(S):
    S = [next(((d, k, p) for x, z, d, k in BOURA if t == "stavba" and p.contains(Point(x, z))), (t, c, p)) for t, c, p in S]
    for jm, L in MISTA.items():
        for druh, kod, obrys in L:
            S = poloz(S, druh, kod, Polygon(obrys).buffer(0))
    S = [next(((d, k, p) for x, z, d, k in PREVED if t in MENI and p.contains(Point(x, z))), (t, c, p)) for t, c, p in S]
    for x, z, r in PRSTENCE:
        q = next(p for t, _, p in S if t == "trava" and p.contains(Point(x, z)))
        S = poloz(S, "zpevnena", 1003, q)
        S = poloz(S, "trava", 401, q.centroid.buffer(r))
    import namesti                                       # až tady: namesti nepotřebuje nic z tohoto modulu při načtení
    return namesti.plochy(S)
