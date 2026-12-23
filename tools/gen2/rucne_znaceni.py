"""Vodorovné značení odečtené okem ze snímku 5 cm tam, kde ulici nezná technická mapa ani OSM: křižovatka K Holyni u zastávky Holyně (postavená s tratí).

Body jsou v pixelech výřezu; výřez = (x levého okraje, z horního okraje, pixelů na metr). vse() → [(oblast, [polygony nátěru])] pro znaceni2.py.
"""
import numpy as np
import shapely
import shapely.ops
from shapely.geometry import LineString, Polygon

V1, V2, V3 = (-1612., 836., 19.), (-1543., 832., 42.), (-1578., 859., 42.)
# předběžná šipka V 9c (délka, stranou vlevo) od paty ve směru pruhu
SIPKA = [(0, -.08), (2.3, 0), (3., .12), (3.41, -.25), (3.7, -.02), (4.81, .21), (3.76, .50), (3.3, .42), (2.6, .25), (2.2, .15), (0, .08)]


def b(v, *P):
    return np.array([(v[0] + x / v[2], v[1] + y / v[2]) for x, y in P])


def cara(P, w):
    return LineString(P).buffer(w / 2, cap_style="flat", join_style="mitre", mitre_limit=2)


def prerus(P, w, carka, mezera):
    l = LineString(P)
    return [cara(shapely.get_coordinates(shapely.ops.substring(l, a, min(a + carka, l.length))), w) for a in np.arange(0, l.length - .2, carka + mezera)]


def cyklista(o, e):
    """Piktogram kola se dvěma šipkami; o = střed, e = směr jízdy."""
    e = np.asarray(e, float) / np.hypot(*e)
    n = np.array([-e[1], e[0]])
    q = lambda u, v: o + e * u + n * v
    G = [shapely.Point(q(u, 0)).buffer(.27).difference(shapely.Point(q(u, 0)).buffer(.17)) for u in (.15, .95)]
    G += [cara([q(.15, 0), q(.45, .42), q(.8, .38), q(.95, 0)], .1), cara([q(.45, .42), q(.55, .05), q(.8, .38)], .1), shapely.Point(q(.78, .72)).buffer(.13), cara([q(.42, .55), q(.7, .6), q(.9, .42)], .12)]
    for u in (-.75, -1.15):
        G.append(cara([q(u - .3, -.42), q(u, 0), q(u - .3, .42)], .14))
    return G


def holyne():
    # šrafovaný ostrůvek mezi pruhy, pruhy skoro vodorovné, po stranách čáry
    G = [cara(b(V1, *P), .48) for P in (((1167, 326), (1218, 329)), ((1112, 350), (1200, 356)), ((1090, 376), (1183, 382)), ((1028, 402), (1140, 407)), ((968, 430), (1083, 435)), ((905, 457), (1032, 461)),
                                        ((845, 483), (978, 485)), ((785, 510), (920, 512)), ((715, 537), (870, 539)), ((657, 565), (818, 566)), ((597, 592), (758, 593)), ((530, 619), (700, 620)))]
    G += [cara(b(V1, (590, 668), (700, 620), (820, 566), (870, 541), (960, 502), (1083, 437), (1190, 390), (1240, 369)), .15),
          cara(b(V1, (480, 645), (620, 580), (760, 515), (900, 450), (1010, 398), (1110, 350), (1167, 322)), .125), cara(b(V1, (1188, 402), (1211, 450)), .5)]
    e = np.array([.909, -.416])
    n = np.array([-.416, -.909])
    for p in b(V3, (70, 512), (455, 340), (836, 164)):
        G.append(Polygon([p + e * u + n * v for u, v in SIPKA]).buffer(0))
    Z = [(Polygon(b(V1, (470, 655), (1165, 312), (1250, 330), (1225, 460), (1185, 405), (590, 690))).union(cara(b(V3, (0, 545), (1000, 95)), 2.4)), G)]
    # slepé rameno za přechodem: šrafa, příčná čára, kolo
    S = Polygon(b(V2, (565, 425), (950, 195), (1015, 293), (605, 565)))
    k = [((840, 205), (1040, 252)), ((800, 238), (1040, 290)), ((745, 276), (1020, 331)), ((690, 311), (990, 371)), ((640, 346), (950, 409)), ((585, 387), (900, 429)), ((530, 427), (860, 472)),
         ((520, 463), (820, 504)), ((520, 501), (800, 540)), ((520, 535), (760, 568))]
    G = [q for q in (shapely.intersection(cara(b(V2, *P), .55), S) for P in k) if q.area > .05]
    G += [cara(b(V2, (565, 428), (950, 198)), .125), cara(b(V2, (605, 562), (1015, 291)), .125), cara(b(V2, (487, 315), (560, 435)), .5), *cyklista(b(V2, (735, 198))[0], (-.86, .51))]
    Z.append((S.buffer(.4).union(cara(b(V2, (480, 303), (566, 445)), 1.2)).union(shapely.Point(b(V2, (750, 190))[0]).buffer(1.6)), G))
    # přechod přes trať: čárkované okraje
    G = prerus(((-1547.7, 832.1), (-1542.5, 839.1)), .25, .8, .8) + prerus(((-1541.6, 830.1), (-1537.4, 836.4)), .25, .8, .8)
    Z.append((shapely.union_all(G).buffer(.3), G))
    return Z


def prejezdy():
    """Přechody, které mapa vede jako kus chodníku přes vozovku (rucne_plochy.PREVED): zvýšený u autobusové točny ve stínu domu a u vjezdu na parkoviště."""
    G = [cara([(-850.53 + .095 * i, 622.87 + .975 * i), (-846.84 + .095 * i, 622.4 + .975 * i)], .48) for i in range(-1, 6)]
    for T in (((625, 250), (690, 226), (690, 264)), ((638, 322), (700, 300), (703, 338)), ((645, 397), (706, 374), (708, 410)), ((333, 517), (280, 500), (282, 535)),
              ((342, 597), (288, 577), (290, 613)), ((350, 660), (297, 645), (298, 680))):
        G.append(Polygon(b((-855., 619., 75.), *T)))
    H = [cara(b((636., -37., 90.), (440 - 26 * i, 392 + 83 * i), (702 - 27 * i, 470 + 85 * i)), .45) for i in range(4)]
    return [(shapely.box(-852.2, 621, -844.8, 628.6), G), (shapely.union_all(H).buffer(.6), H)]


def vse():
    return [(z, [p for g in G for p in shapely.get_parts(g) if p.geom_type == "Polygon"]) for z, G in holyne() + prejezdy()]
