"""Dětské dopravní hřiště u školy: uličky, chodníky, trávníky, zebry, semafory a značky v dětské velikosti.

Technická mapa ho nezná (jedna zpevněná plocha). Osy uliček, chodníky a trávníky jsou z OpenStreetMap a souhlasí se snímkem 5 cm; šířky a zbytek ze snímku.
"""
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

from rucne_plochy import poloz  # noqa: E402

HRISTE = 595097625
TRAVNIKY = range(1089652173, 1089652186)
ULICKY = (1089652157, 1089652158, 1089652159, 1089652160, 1089652161, 1089652162, 1089652163)
CHODNICKY = (1089652165, 1089652166, 1089652170, 1089652171, 1089652172, 1089652169)
PARKOVISTE = [(244.4, -506.4), (251.4, -510), (257.7, -501.8), (248.6, -496.1)]
CIHLOVA = [(235.6, -491.8), (237, -492), (238.4, -499.9), (239.6, -502.2), (244.6, -504.5), (246.2, -501.3), (240.9, -499.9), (239.3, -490.6), (240.9, -487), (239.2, -485.3), (236, -490.5)]
PLACEK = [(244.4, -487.1), (246.8, -483), (248.6, -478), (251.4, -476.4), (254.3, -477.4), (255.4, -479.9), (254.9, -482.4), (253, -479.9), (249.9, -481.8), (246.8, -485.5)]
U_BUNEK = [(251.1, -514.3), (253, -516.8), (255.5, -518.6), (258, -520.5), (262.1, -523), (263.2, -521.8), (263, -520.2), (257.4, -515.2), (253, -512.7)]
# zebry: střed, délka přechodu napříč uličkou, úhel osy uličky (stupně, x k východu, z k jihu)
SMER = 60.                                                   # sklon sítě uliček
ZEBRY = ((259.6, -503.4, 2.9, SMER), (264.8, -501, 2.9, SMER - 90), (259, -497.5, 2.9, SMER - 90), (264.3, -496, 2.9, SMER), (257.8, -514, 2.9, SMER - 90), (281.1, -505.7, 2.9, SMER),
         (255.6, -483.3, 2.7, 100), (287.9, -503.4, 1.6, SMER - 90))
BUNKY = ((257., -523.4), (259.6, -524.9))                    # dvě buňky zázemí
SEMAFORY = ((261.2, -503.2, 0), (265.5, -499.3, 1), (262.8, -495.6, 2), (258.4, -499.6, 3))
ZNACKY = ((269.6, -515.3, "obj"), (266.6, -520.2, "obj"), (277.6, -526.2, "obj"), (276.4, -517.3, "obj"), (283.2, -511.8, "stop"), (277.6, -508.9, "hlavni"), (258.2, -511.4, "prechod"),
          (253.2, -514.6, "prechod"), (283., -507.4, "prechod"), (279.3, -503.8, "prechod"), (252.9, -485.2, "prechod"), (258.2, -481.6, "prechod"), (289.7, -511.2, "stop"),
          (270.6, -494.6, "hlavni"), (271.3, -534.4, "zakaz"), (288.3, -533.2, "zakaz"))


def cary(ids):
    N, W, _ = geo.osm()
    o = []
    for i in ids:
        p = geo.pts(N, W[i])
        o.append(np.c_[p[:, 0], -p[:, 1]])
    return o


def tvary():
    """{jméno: plocha}: trávníky, uličky, chodníky, parkoviště a dláždění."""
    U = shapely.union_all([Polygon(q).buffer(0) for q in cary(TRAVNIKY)])
    chod = shapely.union_all([LineString(q).buffer(.72, cap_style="flat") for q in cary(CHODNICKY)] + [Polygon(PLACEK).buffer(0), Polygon(U_BUNEK).buffer(0)])
    chod = shapely.difference(chod, U.buffer(-.05))
    par = shapely.difference(Polygon(PARKOVISTE), U.buffer(.02))
    ul = shapely.union_all([LineString(q).buffer(1.55, cap_style="flat") for q in cary(ULICKY)]).buffer(.6).buffer(-.6)
    ul = shapely.difference(ul, shapely.union_all([U, chod, par]))
    ul = shapely.union_all([g for g in shapely.get_parts(ul) if g.area > 3])
    return dict(hranice=Polygon(cary([HRISTE])[0]).buffer(1.5), chodnik=chod, ulicky=ul, parkoviste=par, cihlova=shapely.difference(Polygon(CIHLOVA), U.buffer(.02)))


def pridej(S):
    T = tvary()
    for druh, kod, p in (("trava", 401, T["hranice"]), ("chodnik", 702, T["chodnik"]), ("chodnik", 702, T["cihlova"]), ("parkoviste", 704, T["parkoviste"]), ("vozovka", 701, T["ulicky"])):
        S = poloz(S, druh, kod, p)
    return S


def zebry():
    """Bílé pruhy přechodů v dětské velikosti: 25 cm pruh, 25 cm mezera, délka 1,7 m: [("bila", Polygon)]."""
    o = []
    for x, z, sirka, uhel in ZEBRY:
        u = np.radians(uhel)
        d, n = np.array([np.cos(u), np.sin(u)]), np.array([-np.sin(u), np.cos(u)])
        k = int((sirka - .2) / .5) + 1
        for i in range(k):
            c = np.array([x, z]) + n * (i - (k - 1) / 2) * .5
            o.append(("bila", Polygon([c + d * a + n * b for a, b in ((-.85, -.125), (.85, -.125), (.85, .125), (-.85, .125))])))
    return o


def kruhovy():
    """Střed kruhového objezdu a jeho poloměr."""
    q = Polygon(cary([1089652173])[0])
    return np.array(q.centroid.coords[0]), float(np.sqrt(q.area / np.pi))


def je_tu(x, z):
    return Polygon(cary([HRISTE])[0]).contains(Point(x, z))


MODRA, BILA, CERVENA, ZLUTA, TMAVA, OCEL = (28, 74, 158), (236, 236, 232), (186, 28, 30), (232, 188, 40), (34, 35, 37), (150, 154, 158)


class Stavby:
    """Drobnosti hřiště: značky ve výšce dětí, semafory, buňky zázemí a zídka kolem plácku."""

    def __init__(self, S):
        self.S, self.G = S, S.G

    def terc(self, c, n, R, k, barva, natoc=0.):
        """Plochý k-úhelník se středem c a vodorovnou normálou n, vidět z obou stran."""
        e = np.array([-n[1], 0, n[0]])
        w = natoc + 2 * np.pi * np.arange(k) / k
        P = np.asarray(c) + R * (np.sin(w)[:, None] * e + np.cos(w)[:, None] * np.array([0, 1, 0]))
        self.G.b(barva, "hladka")
        for i in range(1, k - 1):
            self.G.ctyr(P[0], P[i], P[i + 1], P[i + 1])
            self.G.ctyr(P[0], P[i + 1], P[i], P[i])

    def znacka(self, x, z, druh, smer):
        g = float(self.S.zem(x, z))
        self.G.b(OCEL, "kov").trubka([[x, g - .1, z], [x, g + 1.42, z]], .024, 6)
        n = np.array([np.cos(smer), np.sin(smer)])
        c = np.array([x + n[0] * .035, g + 1.24, z + n[1] * .035])
        o = np.array([n[0], 0, n[1]]) * .006
        if druh == "obj":                                    # modrý kruh kruhového objezdu
            self.terc(c, n, .21, 20, MODRA)
            self.terc(c + o, n, .10, 3, BILA)
        elif druh == "stop":
            self.terc(c, n, .22, 8, BILA, np.pi / 8)
            self.terc(c + o, n, .20, 8, CERVENA, np.pi / 8)
        elif druh == "hlavni":
            self.terc(c, n, .23, 4, BILA)
            self.terc(c + o, n, .17, 4, ZLUTA)
        elif druh == "prechod":
            self.terc(c, n, .27, 4, MODRA, np.pi / 4)
            self.terc(c + o, n, .15, 3, BILA)
        else:                                                # zákaz vjezdu
            self.terc(c, n, .21, 20, CERVENA)
            e = np.array([-n[1], 0, n[0]])
            self.G.b(BILA, "hladka")
            q = [c + o - e * .14 - [0, .035, 0], c + o + e * .14 - [0, .035, 0], c + o + e * .14 + [0, .035, 0], c + o - e * .14 + [0, .035, 0]]
            self.G.ctyr(*q)
            self.G.ctyr(*q[::-1])

    def semafor(self, x, z, k):
        g = float(self.S.zem(x, z))
        self.G.b(TMAVA, "kov").trubka([[x, g - .1, z], [x, g + 1.75, z]], .035, 7)
        u = np.radians(SMER + 90 * k)
        n = np.array([np.cos(u), np.sin(u)])
        self.G.kvadr([x + n[0] * .06, g + 1.28, z + n[1] * .06], n, .14, .5, .17, True)
        for i, b in enumerate(((44, 112, 60), (120, 92, 26), (206, 40, 34)) if k % 2 else ((52, 196, 96), (120, 92, 26), (92, 26, 24))):
            self.terc([x + n[0] * .135, g + 1.36 + .15 * i, z + n[1] * .135], n, .055, 12, b)

    def vse(self):
        with self.S.zblizka():
            s, _ = kruhovy()
            for x, z, d in ZNACKY:
                a = np.arctan2(z - s[1], x - s[0]) if d == "obj" else np.radians(SMER) + (int(x) % 2) * np.pi / 2
                self.znacka(x, z, d, a)
            for x, z, k in SEMAFORY:
                self.semafor(x, z, k)
        u = np.radians(SMER)
        e = np.array([np.cos(u), np.sin(u)])
        for i, (x, z) in enumerate(BUNKY):
            g = float(self.S.zem(x, z))
            q = np.array([[3, 1.2], [3, -1.2], [-3, -1.2], [-3, 1.2], [3, 1.2]]) @ np.stack([e, [-e[1], e[0]]]) + [x, z]
            self.S.prekazka(q, -300., 900.)
            self.G.b((196, 200, 198) if i else (176, 186, 190), "kov").kvadr([x, g - .1, z], e, 6., 2.75, 2.4)
            self.G.b((120, 126, 128), "kov").kvadr([x, g + 2.6, z], e, 6.12, .12, 2.52, True)
            c = np.array([x, z]) + e * 3.02
            self.G.b((226, 228, 226), "hladka").kvadr([c[0], g + .02, c[1]], e, .05, 2.02, .9)
            self.G.b((70, 86, 98), "sklo").kvadr([c[0], g + 1.2, c[1]], e, .06, .6, .5)
        P = np.array([(246.4, -482.6), (247.3, -479.9), (248.8, -477.7), (251.4, -476.3), (254.1, -477.2), (255.6, -479.6)])
        v = np.asarray(self.S.zem(P[:, 0], P[:, 1]), float)
        self.S.zed(P, v - .3, v + .46, .38, (172, 166, 154), "beton")
        print("dopravní hřiště: značek", len(ZNACKY), "semaforů", len(SEMAFORY), "buněk", len(BUNKY))
