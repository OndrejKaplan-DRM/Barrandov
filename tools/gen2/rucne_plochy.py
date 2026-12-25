"""Místa, kde je technická mapa zastaralá nebo příliš hrubá: plochy překreslené ručně podle snímku 5 cm z března 2025.

MISTA: každé místo je seznam (druh, kód, obrys) v pořadí, v jakém se plochy kladou na sebe; pozdější překryje dřívější. Vyřezává se ze zpevněných ploch
a zeleně, domy, trať a voda zůstávají. PREVED mění druh celé plochy, ve které leží bod; PRSTENCE dělá z kruhového ostrova dlážděný prstenec s trávníkem.
"""
import os
import sys

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
from paluby import CESTY  # noqa: E402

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
# pásy suché trávy kolem parkoviště mezi tratí a ulicí K Barrandovu, vyšlapané pěšiny
PAS_S = [(-783.3, 205.8), (-750, 200.3), (-746.5, 200), (-720.3, 195.1), (-716, 195.9), (-709.3, 194.8), (-707, 196.5), (-705.6, 200), (-705.2, 204), (-708.4, 203.9), (-715, 204.4), (-755, 206.9), (-779.3, 208.8)]
PAS_J = [(-782.6, 213.5), (-779.3, 213.5), (-778.4, 223.5), (-759, 222.3), (-737, 220.9), (-711, 219.1), (-707.7, 218.8), (-707.6, 214.3), (-703.9, 215.4), (-702, 218.3), (-702.1, 221.8), (-704, 224.4), (-707.2, 226.2),
         (-717, 225.2), (-720.8, 225.2), (-737, 226.6), (-747, 227.3), (-759, 227.1), (-762.5, 227.2), (-769.4, 228.3), (-776.3, 231.2), (-780.4, 230.9), (-781.2, 228.6), (-781.6, 224.6), (-782.6, 218.5)]
PESINY = (([(-781, 206.3), (-768, 205.2), (-755, 203.2), (-737, 202.2), (-726, 200.2), (-717.7, 198.7), (-710, 196.5)], .5), ([(-710.6, 224.9), (-705.2, 217.7)], .45))
MISTA = {
    "K Holyni": [("trava", 400, list(Polygon(CHODNIK_J + VJEZD + STEZKA).convex_hull.buffer(.5).exterior.coords)), ("chodnik", 702, CHODNIK_J), ("chodnik", 702, STEZKA),
                 ("chodnik", 702, CHODNIK_S), ("vozovka", 701, VOZOVKA), ("vozovka", 701, VJEZD), ("zpevnena", 1003, OBRUBA)],
    "parkoviště u trati": [("trava", 401, PAS_S), ("trava", 401, PAS_J), *(("chodnik", 799, list(LineString(c).buffer(w).exterior.coords)) for c, w in PESINY)],
    "Slivenec": [("zpevnena", 1003, NASTUP_P), ("zpevnena", 1003, NASTUP_O)],
    # roh K Barrandovu × tramvaj: chodník od přejezdu k přechodu mezi dvěma trávníky, které třídění zalilo asfaltem
    "roh u přejezdu": [("vozovka", 701, [(-816, 210.9), (-800.5, 208), (-800, 219), (-806, 218.5), (-816, 213.6)]),
                       ("trava", 401, [(-816, 210.8), (-803.6, 208.6), (-802.2, 213), (-803, 217), (-805, 217.5), (-809.5, 213.9), (-816, 212.4)]),
                       ("trava", 401, [(-791.9, 208.9), (-783.3, 208.7), (-779.2, 208.8), (-779, 215), (-780.8, 223.6), (-777.4, 231.2), (-782, 230.8), (-784.5, 229.8), (-787.2, 227.6),
                                       (-789, 224.5), (-790, 220), (-790.9, 213)]),
                       ("chodnik", 702, [(-792.2, 206.4), (-783.4, 206.4), (-782.9, 214.6), (-782, 220), (-781, 228.9), (-777.4, 229.1), (-777.4, 231.2), (-782, 230.8), (-783.2, 230.4),
                                         (-784.3, 220), (-784.9, 214.8), (-785.4, 209), (-791.9, 209)])],
    # keře mezi stáními u obchodního centra a osázený záhon na rohu ulice, v dubnu hnědé jako asfalt
    "záhony u stání": [("trava", 401, [(-50.8, -218.5), (-53, -214), (-55.8, -208), (-57.7, -201), (-58.4, -197), (-59.8, -194.5), (-61, -190.8), (-59.4, -190.8), (-58.2, -194), (-57, -197),
                                       (-56, -200), (-54, -205), (-52.8, -208), (-50.6, -213.5), (-49.1, -218.5)]),
                       ("trava", 401, [(-67.8, -187.4), (-63, -186.2), (-64, -182.4), (-66.6, -183), (-68.2, -185)]),
                       ("trava", 401, [(-62.3, 103.2), (-55, 98.9), (-49, 95.9), (-44.6, 93.4), (-43, 93.5), (-41.6, 97), (-40.4, 99.7), (-45, 102.5), (-50.5, 105.3), (-58.5, 109.8)])],
    # chodník mezi parkovištěm a ulicí, který technická mapa vede jako stavbu se schody
    "chodník u stání": [("chodnik", 702, [(1041.3, 452.6), (1042.6, 452.6), (1045, 455.4), (1048.6, 460), (1050.2, 462), (1054, 467), (1057.5, 471.5), (1059.4, 474), (1057.5, 474.8), (1054.5, 470.7),
                                          (1052.4, 468.3), (1048.9, 463.5), (1045.5, 459), (1043.4, 456.6)])],
    # zelená guma s malovanými terči u školky, kterou třídění vzalo jako asfalt
    "hřiště u školky": [("hriste", 901, [(-262.7, -460.3), (-257.2, -458.2), (-256.3, -459.8), (-252, -458), (-252.3, -455.6), (-254.7, -449.1), (-265.3, -453.2)])],
}
BREHY = ((498, -873),)
BOURA = ((-1536, 856, "trava", 400), (-1558, 854.7, "vozovka", 701), (1051.8, 464.4, "vozovka", 701))      # stavby z mapy, které už nestojí
PREVED = ((-1822, 1066, "vozovka", 701), (-1882, 1031, "vozovka", 701), (-1135, 299, "trava", 401), (-849, 625, "vozovka", 701), (641, -32, "vozovka", 701),
          (162, -126, "trava", 400), (996, 504, "trava", 400), (-37, -331, "trava", 400), (-629, 518, "chodnik", 702), (-1849, 1083, "trava", 401))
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


def brehy(S):
    """Pás mezi ulicí a potokem, který mapa vede s kusem ulice jako jednu plochu: asfalt je jen podél osy ulice, zbytek je zalesněný břeh."""
    sys.path.insert(0, "/home/claude/barrandov/gen")
    import geo
    N, W, _ = geo.osm()
    for x, z in BREHY:
        p = next(p for t, _, p in S if t == "vozovka" and p.contains(Point(x, z)))
        L = [LineString(geo.pts(N, W[i])[:, :2] * (1, -1)) for i, (u, t) in W.items() if t.get("highway") in ("residential", "service", "unclassified", "tertiary", "secondary") and len(u) > 1]
        ulice = shapely.union_all([g.buffer(3.4, cap_style="flat") for g in L if g.intersects(p)])
        S = poloz(S, "les", 200, shapely.difference(p, ulice).buffer(-.5).buffer(.52))
    return S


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
    for c, w in CESTY:
        S = poloz(S, "chodnik", 702, LineString(c).buffer(w / 2))
    S = brehy(S)
    import namesti                                       # až tady: namesti nepotřebuje nic z tohoto modulu při načtení
    return namesti.plochy(S)
