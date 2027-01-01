"""Červená věž se samoobsluhou na Trnkově náměstí (170483): ostrý roh, který 3D model města zná jen jako plný hranol.

Podle kolmých pohledů do fotogrammetrie (tools/sondy/dvojice.py pruceli, 1. 1. 2027) je klín nad přízemím otevřený: jediný pilíř na špici, tři trámy s parapety
po dvou patrech, mezi nimi trojúhelníkové terasy a vložené balkony, nahoře atika s vodorovnými průřezy kolem celé věže. Skrz roh je vidět nebe.
budovy.py stěny klínu sníží na přízemí (uprav), stavby.py postaví rám (Klin.vse), průčelí věže a rotundu popisují RUCNI ve fasady_rucne.py (pruceli).
"""
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon

from pruceli import zapisy
from spolecne import vystup

DUM = 170483
A, C, SPICE = np.array([-642.52, 263.2]), np.array([-639.6, 268.42]), np.array([-648.62, 270.3])      # paty klínu na věži a špice (x, z)
PODLAHA, VRSEK = 28.45, 55.1                             # podlaha první terasy a horní hrana atiky
TRAMY = ((28.2, 29.2), (33.6, 35.1), (39.6, 41.1), (45.65, 47.2), (54.35, VRSEK))
TERASY, VLOZENE = (34.35, 40.35, 46.35), (31.35, 37.35, 43.35)
CERVENA, TMAVA, PAS = (.47, .085, .042), (.17, .08, .07), (.62, .60, .55)
RAM = (182, 83, 58)                                      # CERVENA v sRGB pro stavebnici


# střešní zahrada kolem rotundy: body ze snímku 5 cm (po dvacetinách metru od −652, 204); střecha je o 28 m výš než terén, na snímku proto posunutá
ZAHRADA_Y = 46.08                                        # rovina střechy je 42 cm pod horní hranou atiky (strechy.py)
_sn = lambda P: np.array(P, float) / 20 + (-652 + 1.7, 204 + 3.8)
ROTUNDA = shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(-623.8, 232.3).buffer(1., 24), 9.3, 7.9), -18)
ZAHRADA = [Polygon(_sn(P)).difference(ROTUNDA) for P in ([(180, 262), (385, 165), (460, 95), (548, 80), (600, 185), (700, 350), (640, 335), (560, 328), (480, 345), (410, 390), (365, 450), (352, 520), (330, 525)],
                                                          [(352, 560), (385, 620), (430, 640), (500, 650), (560, 770), (490, 800), (350, 590)])]
# výška, poloměr: dva stromky se světlou korunou, keře a živý plot podél atiky
ROSTLINY = [(490, 120, 3.2, 2.1), (275, 245, 3.4, 2.2), (235, 308, 1.8, .9), (418, 160, 1.6, .8), (330, 215, 1.5, 1.), (350, 290, 1.7, 1.1), (245, 360, 1.2, 1.2), (290, 350, 1.1, 1.2), (325, 385, 1.6, 1.1),
            (300, 440, 1.5, 1.2), (325, 480, 1.5, 1.), (285, 400, 1.3, 1.), (200, 270, 1.1, .9), (540, 165, 1.2, .9), (505, 165, 1., .8), (600, 235, 1.1, .7), (440, 655, 1.4, 1.), (510, 765, 1.5, 1.1),
            (470, 730, 1., .8), (500, 690, .7, .7), (225, 290, .9, .9), (380, 200, .9, .8), (555, 120, .9, .7), (640, 290, .9, .7)]


def plocha_zahrady():
    """Zahrada dotažená k atice: kus střechy kolem ploch ze snímku."""
    st = max((p for p, y, k, _ in vystup("budovy.pkl")["strechy"] if k == DUM and abs(y - 46.5) < .05), key=lambda p: p.area)
    return [g for g in shapely.get_parts(st.buffer(-.42, join_style="mitre").intersection(shapely.union_all(np.array(ZAHRADA, object)).buffer(2.2)).difference(ROTUNDA)) if g.area > 4]


def zahrada():
    """Rostliny střešní zahrady pro aplikaci: [[x, y, z, výška, poloměr], …]."""
    return [[round(float(x), 2), ZAHRADA_Y + .25, round(float(z), 2), v, r] for (x, z), (_, _, v, r) in zip(_sn([p[:2] for p in ROSTLINY]), ROSTLINY)]


def uprav(k, t):
    """Trojúhelníky plného hranolu klínu (…, 3) sníží na podlahu první terasy; zadní stěna se tím protáhne dolů."""
    if k != DUM:
        return t
    klin = Polygon([A, C, SPICE]).buffer(.35)
    m = (np.abs(t[..., 1] - 46.31) < .12) & shapely.contains_xy(klin, t[..., 0], t[..., 2])
    if m.any():
        t = t.copy()
        t[..., 1] = np.where(m, PODLAHA, t[..., 1])
    return t


def pruceli():
    """Zápisy stěn věže a rotundy pro RUCNI."""
    F = [28.35 + 2.99 * i for i in range(8)]
    seda, spodek = (.24, .25, .26), [(-99, 99, -99, 28.2, TMAVA)]
    out = zapisy(DUM, -634., 267.5, 173, F, okna=[(a, b, F[7], F[0], .85, 2.1) for a, b in ((-5.5, -3.1), (-.4, 1.4), (6.9, 9.7))],
                 balkony=[(3.3, 5.8, F[5], [seda] * 6)], barvy=[(-99, 99, -99, 99, CERVENA)] + spodek + [(-99, 7.5, 25.1, 27.1, PAS)], P=2.99, mez=60., odchylka=.985, hloubka=(-1.6, 1.6))
    out.update(zapisy(DUM, -635.5, 255.5, 308.8, F, okna=[(a, b, F[7], F[0], .85, 2.1) for a, b in ((-5.1, -2.2), (3.3, 5.), (7.7, 10.2))] + [(-1.1, 0., F[7], F[6], .85, 2.1)],
                      balkony=[(-1.2, 1.7, F[5], [seda] * 6)], barvy=[(-99, 99, -99, 99, CERVENA)] + spodek + [(3.2, 99, 25.1, 27.1, PAS), (-1.2, 1.7, 24., 28.2, (.66, .66, .64))], P=2.99, mez=60., odchylka=.985, hloubka=(-1.6, 1.6)))
    # přízemí klínu (horní hrana je po úpravě podlaha první terasy) a stěna bytů za terasami
    y = PODLAHA
    for i, a, b, c, d in ((16, 3.5, 99, 3.6, 5.9), (15, 0, 5.1, 2.6, 4.4)):
        out[DUM, i] = dict(P=2.99, yp=.1, barvy=[(0, 99, -9, 99, TMAVA), (a, b, y - 27.1, y - 25.1, PAS)], okna=[(c, d, y - 26.9, y - 25.5)], lod=[])
    out[DUM, 86] = dict(P=2.99, yp=(52.3 - 49.3) % 2.99, barvy=[(0, 99, -9, 99, CERVENA)], okna=[(a, b, 52.3 - f - 2.15, 52.3 - f - .1) for f in F for a, b in ((.5, 2.4), (3.4, 5.4))], lod=[])
    return out


def severni():
    """Severní a západní průčelí téhož domu: dole béžové, nahoře bílé, lodžie mezi okny (kolmé pohledy do fotogrammetrie, azimuty 332 a 242)."""
    bezova, bila, seda, zabr = (.58, .50, .385), (.66, .67, .68), (.50, .50, .52), (.34, .37, .39)
    a = dict(x=-606., z=214., az=332)
    out = zapisy(DUM, F=(33.65, 30.65, 27.65), okna=[(u, v, 33.65, 27.65, .85, 2.3) for u, v in ((-3.1, -.9), (1.4, 3.6), (10.8, 13.1), (16.1, 18.1))], balkony=[(4.3, 9.2, 33.65, [zabr] * 3)],
                 barvy=[(-99, 99, -99, 99, bila), (-99, 99, 26.9, 37.6, bezova), (-99, 99, -99, 26.9, seda), (-99, 99, -99, 23., (.17, .17, .18))], hloubka=(10., 13.6), mez=20., **a)
    out.update(zapisy(DUM, F=(44.35, 41.35, 38.35), okna=[(u, v, 44.35, 38.35, .85, 2.1) for u, v in ((-3.3, -1.7), (.9, 2.6), (5.1, 8.), (10.2, 11.7), (12.1, 13.6))],
                      barvy=[(-99, 99, -99, 99, bila)], hloubka=(-21., -19.), mez=20., **a))
    F = (42.85, 39.85, 36.85, 33.85, 30.85, 24.6)
    out.update(zapisy(DUM, -628., 222., 242, F, okna=[(u, v, 42.9, 42.8, .85, 2.3) for u, v in ((-7.5, -5.4), (-.3, 1.2), (1.7, 4.2), (12.7, 14.), (14.6, 16.5), (17.6, 21.4))]
                      + [(u, v, 42.9, 30.8, .85, 2.3) for u, v in ((6.3, 7.6), (7.9, 10.5))] + [(u, v, 24.7, 24.5, 1., 2.4) for u, v in ((-5., -3.2), (.2, 2.), (13., 15.4), (17., 18.7))],
                      balkony=[(-7.5, -1.3, 39.9, [zabr] * 2), (-.9, 5.3, 39.9, [zabr] * 2), (11.6, 16.9, 39.9, [zabr] * 4), (17.3, 22.2, 39.9, [zabr] * 4)],
                      barvy=[(-99, 99, -99, 99, bila), (-99, 5.3, -99, 34.6, (.68, .62, .53)), (-99, 99, -99, 22.6, (.20, .20, .21))], hloubka=(10.5, 11.5), mez=100.))
    return out


def rotunda():
    """Rotunda nad střešní zahradou: hnědočervené zdivo a dvě řady oken dokola, stěny 3D modelu mají různou výšku (střecha je šikmá)."""
    import os
    import pickle
    from spolecne import DATA, O
    out, CIHLOVA = {}, (.215, .078, .060)
    if not os.path.exists(DATA + "fas/%d.pkl" % DUM):
        return out
    with open(DATA + "fas/%d.pkl" % DUM, "rb") as f:
        W = pickle.load(f)["walls"]
    for i, w in enumerate(W):
        t = w["tri"].reshape(-1, 3)
        x, z = t[:, 0] - O[0], O[1] - t[:, 1]
        y1, n = w["z1"] - 300, np.array([w["n"][0], -w["n"][1]])
        r = np.array([(x.min() + x.max()) / 2 + 623.8, (z.min() + z.max()) / 2 - 232.3])
        if not (51.4 < y1 < 54. and np.hypot(*r) < 9.6 and n @ r / max(np.hypot(*r), .1) > .8):
            continue
        L = float(np.hypot(np.ptp(x), np.ptp(z)))
        k = max(1, int(L / 1.25))
        s = L / k
        okna = [(a, b, y1 - h, y1 - d) for h, d in ((51.3, 49.65), (48.75, 46.95)) if y1 - h > .25 for j in range(k) for a, b in ((j * s + .12, (j + 1) * s - .12),)] if L > 1. else []
        out[DUM, i] = dict(P=2.99, yp=(y1 - 49.1) % 2.99, barvy=[(0, 99, -9, 99, CIHLOVA)], okna=okna, lod=[])
    return out


class Klin:
    def __init__(self, S):
        self.S, self.G = S, S.G

    def trubka(self, *P, r=.03):
        self.G.b((150, 152, 154), "kov").trubka(P, r, 6)

    def hranol(self, a, b, y0, y1, tl=.4, ven=.03):
        """Trám mezi body a, b (x, z): lícem ven (vlevo od směru), tl do hloubky."""
        d = (b - a) / np.hypot(*(b - a))
        n = np.array([d[1], -d[0]])
        m = (a + b) / 2 + n * (ven - tl / 2)
        self.G.kvadr([m[0], y0, m[1]], d, float(np.hypot(*(b - a))), y1 - y0, tl, dno=True)

    def zabradli(self, P, y):
        """Skleněná výplň a madlo po lomené čáře."""
        for a, b in zip(P[:-1], P[1:]):
            d = (b - a) / np.hypot(*(b - a))
            m = (a + b) / 2
            self.G.b((96, 108, 112), "plexi").kvadr([m[0], y + .08, m[1]], d, float(np.hypot(*(b - a))) - .06, .86, .02)
            self.trubka([a[0], y + 1.02, a[1]], [b[0], y + 1.02, b[1]])
            for q in (a, b):
                self.trubka([q[0], y, q[1]], [q[0], y + 1.02, q[1]], r=.022)

    def vse(self):
        G, zem = self.G, self.S.zem
        a, c = (A - SPICE) / np.hypot(*(A - SPICE)), (C - SPICE) / np.hypot(*(C - SPICE))
        g = float(zem(*SPICE)) - .6
        G.b(RAM, "omitka")
        pil = Polygon([SPICE, SPICE + a * 1.45, SPICE + c * 1.45])
        G.deska(pil, VRSEK, VRSEK - g)
        self.S.prekazka(np.asarray(pil.exterior.coords)[:-1], np.full(3, g), np.full(3, g + 3.))
        for y0, y1 in TRAMY:                             # obě strany klínu; pořadí bodů tak, aby líc mířil ven
            for p, q in ((SPICE + a * 1.3, A), (C, SPICE + c * 1.3)):
                G.b(RAM, "omitka")
                self.hranol(p, q, y0, y1)
                G.b((168, 172, 174), "kov")
                self.hranol(p, q, y1, y1 + .04, .46, .06)      # oplechování parapetu
        troj = Polygon([A + (SPICE - A) * .0, C, SPICE]).buffer(-.3, join_style="mitre")
        for y in TERASY:
            G.b((196, 190, 180), "dlazba").deska(troj, y, .32)
        for y in VLOZENE:
            p, q = A - a * 4.3, C - c * 4.3
            G.b((196, 190, 180), "beton").deska(Polygon([A, p, q, C]), y, .24)
            self.zabradli([A - a * .1, p, q, C - c * .1], y)
        # atika věže: nad střechou plný pás, vodorovné průřezy a horní trám
        rohy = (C, C + np.array([.996, -.091]) * 16.29, A + np.array([.628, -.778]) * 16.03, A)
        for (p, q, prurezy) in ((rohy[0], rohy[1], ((1.1, 7.3), (8.9, 15.6))), (rohy[3], rohy[2], ((1.1, 7.5),))):
            d, L = (q - p) / np.hypot(*(q - p)), float(np.hypot(*(q - p)))
            obr = (lambda u, v: (p + d * v, p + d * u)) if p is rohy[0] else (lambda u, v: (p + d * u, p + d * v))      # líc ven
            G.b(RAM, "omitka")
            self.pas(obr, 0., L, 52.2, 53.3)
            self.pas(obr, 0., L, 54.4, VRSEK)
            kraje = [0., *[v for s in prurezy for v in s], L]
            for u, v in zip(kraje[::2], kraje[1::2]):
                self.pas(obr, u, v, 53.3, 54.4)
            G.b((168, 172, 174), "kov")
            self.pas(obr, 0., L, VRSEK, VRSEK + .04)
        for g in plocha_zahrady():                       # kačírek podél atiky, uvnitř zemina
            G.b((188, 184, 176), "sterk").deska(g, ZAHRADA_Y + .06, .06)
            for q in shapely.get_parts(g.buffer(-.5, join_style="mitre")):
                if q.area > 2:
                    G.b((104, 100, 62), "sterk").deska(q, ZAHRADA_Y + .24, .2)
        s, d = _sn([(432, 245)])[0], np.array([.91, -.41])
        n = np.array([-d[1], d[0]])
        G.b((126, 92, 66), "drevo")
        for u in (-1.45, 1.45):
            for v in (-1.9, 1.9):
                q = s + d * u + n * v
                G.kvadr([q[0], ZAHRADA_Y + .2, q[1]], d, .12, 2.2, .12)
            q = s + d * u
            G.kvadr([q[0], ZAHRADA_Y + 2.4, q[1]], n, 4.3, .16, .08, dno=True)
        for v in np.linspace(-1.95, 1.95, 11):
            q = s + n * v
            G.kvadr([q[0], ZAHRADA_Y + 2.56, q[1]], d, 3.4, .12, .05, dno=True)
        print("klín na Trnkově náměstí: trámů", 2 * len(TRAMY), "teras", len(TERASY) + len(VLOZENE))

    def pas(self, ob, u, v, y0, y1):
        if v - u > .05:
            self.hranol(*ob(u, v), y0, y1, .35, .02)
