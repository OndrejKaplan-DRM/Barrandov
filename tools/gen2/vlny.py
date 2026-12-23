"""Dva obytné domy s vlnitými balkony po celém severním průčelí: (842, -243) a (767, -262).

3D model města má u prvního jen obrys střechy, tedy kraj balkonů, a stěnu pod ním až k zemi (z údolí hladká bílá zeď), u druhého jen dům bez balkonů.
Skutečnost je odečtená z fotogrammetrie s metrovou mřížkou: podlahy po 3,02 m, vlnité desky se zábradlím z tahokovu, za nimi pilovitě lámaná stěna
s francouzskými okny a příčkami. Lámaná stěna prvního domu jsou pásy pro pasy.py (vlastní okna, záclony, světla), desky, zábradlí a příčky kreslí stavby.py.
"""
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

P = 3.02
PODLAHY = (-4.25, -1.25, 1.8, 4.82, 7.85, 10.88, 13.9, 16.9, 19.9)
BILA, TAHOKOV, SOKL = (232, 232, 228), (150, 154, 158), (138, 140, 141)
OMITKA, BILA_L = (.74, .74, .72), (.72, .72, .70)        # omítka a plné zábradlí jižních balkonů (lineárně)


class Prumet:
    """Souřadnice průčelí: u doprava při pohledu zvenku, v ven z domu."""

    def __init__(self, x, z, azimut):
        a = np.radians(azimut)
        self.stred, self.ex, self.ev = np.array([x, z]), np.array([-np.cos(a), -np.sin(a)]), np.array([np.sin(a), -np.cos(a)])

    def xz(self, q):
        q = np.asarray(q, float)
        return self.stred + q[..., :1] * self.ex + q[..., 1:] * self.ev

    def uv(self, q):
        q = np.asarray(q, float) - self.stred
        return np.stack([q @ self.ex, q @ self.ev], -1)


# --- první dům: kraj balkonů je v modelu města, stěna za nimi z fotogrammetrie ----------------------------------------
DUM = 332821
VLNA = np.array([[800 + float(a), -250 + float(b)] for a, b in (r.split(",") for r in (     # kraj balkonů od východního rohu k západnímu, 5 cm
    "70.99,-0.96 71.21,-1.67 71.33,-2.48 71.34,-3.37 71.25,-4.03 70.85,-5.30 70.30,-6.27 70.04,-6.55 69.36,-6.90 68.98,-6.97 68.58,-6.93 67.40,-6.60 66.35,-5.98 64.68,-4.35 "
    "63.93,-3.45 62.70,-2.44 62.18,-2.19 61.51,-2.18 60.41,-2.70 59.89,-2.84 58.82,-2.88 58.30,-2.78 57.79,-2.61 56.75,-1.95 55.06,-0.45 54.57,-0.28 54.02,-0.39 53.19,-1.16 "
    "52.46,-1.66 51.50,-1.91 50.51,-1.83 50.04,-1.68 49.19,-1.16 47.85,0.67 47.29,1.17 46.84,1.38 45.93,1.54 45.47,1.50 44.66,1.16 44.13,1.10 43.08,1.21 42.10,1.63 40.83,2.91 "
    "40.62,2.97 40.29,2.91 40.12,2.51 39.62,1.99 38.95,1.74 38.24,1.80 37.01,2.54 36.61,2.68 35.78,2.71 34.80,2.50 34.40,2.53 34.03,2.64 33.41,3.06 32.65,4.31 32.21,4.87 "
    "31.38,5.30 30.36,5.48 29.84,5.45 29.11,5.18 28.59,5.11 27.55,5.20 26.59,5.60 25.35,6.60 24.89,6.87 23.93,7.16 23.42,7.19 22.89,7.03 21.68,6.20 21.35,6.05 20.37,5.93 "
    "19.39,6.12 18.52,6.62 17.74,7.72 17.09,8.17 16.29,8.32 15.92,8.28 15.22,7.99 14.56,7.93 13.73,8.14 13.04,8.63 12.29,9.71 11.41,10.43 10.37,10.86 8.43,11.14 7.79,11.42 "
    "6.89,12.09 6.21,12.99 6.04,13.56 6.04,14.22 6.20,14.81 6.40,15.18 6.92,15.73 7.52,16.21 8.86,16.96").split())])
A1 = Prumet(842., -246., 342)
# rohy pily (u, v), od nich na východ ustupuje příčka 2,3 m a začíná stěna dalšího bytu
ROHY = ((-28.3, -1.1), (-20.3, -1.1), (-12.8, -.4), (-4.5, .2), (3.5, 2.2), (11.8, 1.45), (20., 2.6), (28.3, 3.2))
KROK = np.array([-.56, -2.23])
KONEC, VYCHOD, ZAPAD = (35.9, 1.2), (-29.1, -4.2), (34.27, -2.98)
# okna v bytech mezi příčkami (u od, u do)
OKNA = (((-27.5, -25.), (-23., -21.4)), ((-19.5, -16.2), (-15.5, -13.8)), ((-11.8, -8.), (-7.2, -6.)), ((-3.8, 0.), (.7, 2.2)),
        ((4.2, 5.6), (6.5, 10.8)), ((12.4, 17.),), ((21., 23.5), (24.1, 26.6)), ((31., 34.6),))
SEKCE1 = ((-40., -12.8, 11.), (-12.8, 3.5, 14.1), (3.5, 20., 16.9), (20., 45., 20.1))      # u od, u do, výška střechy

# --- druhý dům: stěny jsou v modelu města, vlna z leteckého snímku ----------------------------------------------------
DUM2 = 329394
A2 = Prumet(767., -262., 13)
LOM2 = ((794.8, -246.2), (796.96, -255.75), (789.55, -257.44), (789.77, -258.43), (782.54, -260.08), (783.42, -263.94), (776.16, -265.59), (776.4, -266.65), (768.95, -268.34),
        (769.77, -272.02), (754.99, -275.39), (756.02, -280.03), (748.81, -281.67), (749.12, -283.07), (740.94, -284.94), (740.1, -281.3))      # kraj stěn (x, z) od východu
RID2 = ((-30.6, -4.), (-31.9, -3.2), (-32.9, -1.4), (-32.7, .6), (-31.2, 1.8), (-28.9, 1.9), (-26.5, 1.7), (-24.6, 2.6), (-22.6, 3.1), (-20.2, 2.9), (-18., 3.3), (-16.9, 4.6),
        (-16.5, 6.2), (-15.3, 7.1), (-13., 7.), (-10.6, 6.9), (-8.9, 7.6), (-7., 8.1), (-4.6, 7.9), (-2.4, 8.3), (-1.5, 9.6), (-1.1, 11.2), (.3, 12.), (2.6, 11.8), (5., 11.7),
        (7.2, 12.3), (9.4, 12.2), (11.6, 12.), (13.2, 12.8), (13.8, 14.4), (14., 15.9), (15.4, 16.9), (17.6, 16.6), (20., 16.9), (21.9, 17.9), (24.2, 18.3), (26.8, 17.9),
        (29.4, 18.5), (31.6, 18.4), (32.9, 16.9), (32.6, 14.9), (31.2, 13.7), (30.6, 13.2))      # řídicí body vlny (u, v)
SEKCE2 = ((-40., -16.2, 14.3), (-16.2, -1., 17.), (-1., 14.1, 20.4), (14.1, 45., 23.5))
PRICKY2 = ((-23., 1.6), (-15.6, 5.6), (-8.1, 6.6), (-.45, 10.4), (7.2, 10.4), (14.7, 15.1), (22.2, 16.5))      # bílé příčky mezi balkony


def hladka(R, n=5):
    """Hladká křivka řídicími body (Catmull–Rom)."""
    R = np.asarray(R, float)
    Q = np.concatenate([[2 * R[0] - R[1]], R, [2 * R[-1] - R[-2]]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    a, b, c, d = Q[:-3, None], Q[1:-2, None], Q[2:-1, None], Q[3:, None]
    S = .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
    return np.concatenate([S.reshape(-1, 2), R[-1:]])


def vrch(u, S=SEKCE1):
    return next(t for a, b, t in S if a <= u < b)


def steny():
    """Úseky lámané stěny: (název, východní bod, západní bod, výška, okna) v souřadnicích průčelí."""
    R = [np.array(r) for r in ROHY]
    out = [("vychod", np.array(VYCHOD), R[0], vrch(-28.), ())]
    for i, r in enumerate(R):
        dalsi = R[i + 1] + KROK if i + 1 < len(R) else np.array(KONEC)
        t = vrch((r[0] + dalsi[0]) / 2)
        out.append(("byt%d" % i, r, dalsi, t, OKNA[i]))
        if i + 1 < len(R):
            out.append(("pricka%d" % (i + 1), dalsi, R[i + 1], max(t, vrch(R[i + 1][0] + .1)), ()))
    return out + [("zapad", np.array(KONEC), np.array(ZAPAD), vrch(35.), ())]


def pasy():
    """Úseky lámané stěny jako předsazená průčelí pro pasy.py."""
    out = []
    for jm, a, b, t, _ in steny():
        A, B = A1.xz(a), A1.xz(b)
        e = (B - A) / np.hypot(*(B - A))                 # při pohledu zvenku doprava: ze severu je vpravo západ
        n = np.array([-e[1], e[0]])
        if n @ A1.ev < 0 and jm.startswith("byt"):
            raise ValueError("lámaná stěna míří do domu")
        h = max(.5, 3.3 / np.hypot(*(B - A)))            # hmoty pod 3 m² budovy.py vynechává
        q = Polygon([A - n * h, B - n * h, B, A])
        out.append(dict(p=shapely.geometry.polygon.orient(q), y=t - .5, atika=t - .5, dum=DUM, n=n.tolist(), D=float(A @ n), a=float(-B @ e), c=float(-A @ e), v=0., jm=jm))
    return out


def na_vlne(m, ex, sir):
    """Leží stěna modelu města celá na kraji balkonů? Tu nahradí lámaná stěna a desky."""
    return all(_VLNA.distance(shapely.Point(m + ex * s * sir)) < .25 for s in (-.4, 0, .4))


_VLNA = LineString(VLNA)


def _rada(x, podlahy, vrsek, od=.8, do=2.4):
    """Stejné okno (x od, x do) ve více patrech: od a do jsou výšky nad podlahou."""
    return [(a, b, vrsek - f - do, vrsek - f - od) for a, b in x for f in podlahy]


def pruceli():
    """Zápisy pro tabulku fasady_rucne.RUCNI: lámaná stěna podle názvu pásu, ostatní podle čísla stěny."""
    B = [(0, 99, -9, 99, OMITKA)]
    out = {}
    for jm, a, b, t, okna in steny():
        v = t - .5
        f = [y for y in PODLAHY if y < t - 2.]
        k = np.hypot(*(b - a)) / max(b[0] - a[0], 1e-6)
        out[DUM, "pás", jm] = dict(P=P, yp=(v - f[-1]) % P, rezy=(), barvy=B, okna=_rada([((c - a[0]) * k, (d - a[0]) * k) for c, d in okna], f, v, .06, 2.38), lod=[])
    st = dict(barvy=B, P=P)

    def zed(dum, i, top, okna=(), lod=None, schody=None, rezy=()):
        """Stěna s podlahami domu: okna (x od, x do, horní a dolní podlaha, výšky nad podlahou), balkony (x od, x do, horní a dolní podlaha), prosklené schodiště."""
        F = [y for y in PODLAHY[::-1] if y < top - 1.5]
        yp = (top - F[0]) % P
        o = [w for a, b, f0, f1, *v in okna for w in _rada([(a, b)], [y for y in F if f1 - .1 <= y <= f0 + .1], top, *v)]
        o += _rada([schody[:2]], [y for y in F if y <= schody[2] + .1], top, .3, 2.75) if schody else []
        patro = lambda f: int(round((top - f - yp) / P))
        out[dum, i] = dict(st, yp=yp, rezy=rezy, okna=o, lod=[(lod[0], lod[1], patro(lod[2]), patro(lod[3]), BILA_L)] if lod else [])
    # jižní strana obou domů: pilovité výklenky s balkony, prosklená schodiště a slepé pilíře
    D = PODLAHY[0]
    zed(DUM, 3, 17.9, [(2.1, 3.8, 13.9, D), (5.6, 7.5, 13.9, 13.9, .3, 2.6)], (4., 7.6, 10.88, D), rezy=(5.5,))
    zed(DUM, 2, 17.9, [(5.7, 7.4, 13.9, 13.9)], (4.2, 7.6, 10.88, D), rezy=(5.5,))
    zed(DUM, 4, 14.9, lod=(4., 7.3, 10.88, D))
    zed(DUM, 5, 14.8, lod=(4., 7.3, 10.88, D))
    zed(DUM, 6, 11.7, [(2., 3.9, D, D)], (4.2, 7.6, 7.85, D))
    zed(DUM, 8, 20.7, lod=(.1, 3.4, 16.9, D))
    zed(DUM, 10, 20.7, schody=(.6, 3., 16.9))
    zed(DUM, 12, 14.6, schody=(.5, 2.9, 7.85))
    zed(DUM, 0, 20.7, [(.5, 2.4, 13.9, D, .5, 2.5), (4., 5.9, 13.9, D, .5, 2.5), (1.5, 3.4, 16.9, 16.9, .5, 2.5)], rezy=(3.75,))
    zed(DUM, 1, 11.7, [(1.5, 4., 7.85, D, .6, 2.5), (5.4, 7.2, 7.85, D, .6, 2.5), (8.9, 10.7, 7.85, D, .6, 2.5)])
    zed(DUM2, 18, 20.4, lod=(.1, 3.6, 16.9, D))
    zed(DUM2, 16, 23.5, schody=(.6, 2.8, 16.9))
    zed(DUM2, 5, 20.4, [(2.2, 3.9, 16.9, D), (5.1, 6.6, 16.9, 16.9)], (4., 7.6, 13.9, D), rezy=(4.5,))
    zed(DUM2, 6, 20.4, [(5.5, 7.3, 16.9, 16.9)], (3.5, 7.4, 13.9, D), rezy=(4.5,))
    zed(DUM2, 31, 20.4, [(5.5, 7.4, 16.9, 16.9), (9.9, 11.5, 16.9, 16.9)])
    zed(DUM2, 7, 17., [(5.4, 7.1, 13.9, 13.9, .1, 2.4)], (3.9, 7.5, 10.88, D), rezy=(4.4,))
    zed(DUM2, 9, 17., [(5.1, 6.8, 13.9, 13.9, .1, 2.4)], (3.7, 7.4, 10.88, D), rezy=(4.4,))
    zed(DUM2, 22, 17., schody=(.3, 2.5, 13.9))
    zed(DUM2, 11, 14.3, [(5.7, 6.7, 10.88, 10.88, .1, 2.4)], (4.3, 7.8, 7.85, D), rezy=(4.5,))
    # severní strana druhého domu: francouzská okna za balkony
    for i, top, o in ((12, 14.3, ((1.3, 3.8), (5.4, 7.4))), (13, 14.3, ((.4, 3.2), (3.6, 6.))), (10, 17., ((.6, 3.8), (5.3, 7.3))), (8, 17., ((.5, 3.2), (3.5, 6.))),
                      (1, 20.4, ((1., 3.6), (3.9, 6.4), (8.4, 11.), (11.3, 13.9))), (4, 23.5, ((.5, 3.3), (4.8, 7.3))), (3, 23.5, ((3.9, 5.8), (6.1, 8.)))):
        zed(DUM2, i, top, [(a, b, 19.9, D, .06, 2.38) for a, b in o])
    for dum, w in ((DUM, (7, 9, 11)), (DUM2, (15, 21, 19))):      # slepé pilíře
        for i in w:
            zed(dum, i, 17.)
    return out


class Vlny:
    """Vlnité desky, zábradlí, příčky a sokl (volá stavby.py)."""

    def __init__(self, S):
        self.G = S.G

    def vse(self):
        L1 = [np.array(VYCHOD)] + [q for _, a, b, *_ in steny()[1:-1] for q in (a, b)] + [np.array(ZAPAD)]
        P1 = [((u, v), (u + .45, v + 1.9), vrch(u + .1)) for u, v in ROHY[1:]]
        P2 = [((u, v - .1), (u, v + 1.55), vrch(u - .9, SEKCE2)) for u, v in PRICKY2]
        m = self.dum(A1, A1.uv(VLNA), np.array(L1), SEKCE1, P1, 4.) + self.dum(A2, hladka(RID2), A2.uv(np.array(LOM2)), SEKCE2, P2, 1.6)
        return "%.0f m2 balkonů na patro" % m

    def dum(self, A, W, lom, sekce, pricky, sokl):
        """W = kraj balkonů, lom = stěna za nimi (obojí od východu na západ v souřadnicích průčelí)."""
        G = self.G
        cele = shapely.make_valid(Polygon(np.concatenate([W, lom[::-1]])))
        cele = max((g for g in shapely.get_parts(cele) if g.geom_type == "Polygon"), key=lambda g: g.area)
        do_sceny = lambda g: shapely.transform(g, A.xz)
        G.b(SOKL, "beton").deska(do_sceny(cele), PODLAHY[0], sokl)
        kraj = LineString(W)
        for u0, u1, t in sekce:
            pruh = shapely.box(u0, -30, u1, 30)
            d = do_sceny(shapely.intersection(cele, pruh))
            G.b(BILA, "omitka").deska(d, t - .02, .5)      # široká bílá římsa kolem střechy
            for y in PODLAHY[1:]:
                if y > t - 2.:
                    continue
                G.b(BILA, "omitka").deska(d, y, .24)
                for g in shapely.get_parts(shapely.intersection(kraj, pruh)):
                    c = A.xz(np.asarray(g.coords))
                    s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
                    a, b, n = c[:-1], c[1:], len(c) - 1
                    for y0, y1, barva, druh in ((y + .04, y + 1.02, TAHOKOV, "tahokov"), (y + 1., y + 1.06, (196, 198, 200), "kov")):
                        UV = np.stack([np.c_[s[:-1], np.full(n, y0 - y)], np.c_[s[1:], np.full(n, y0 - y)], np.c_[s[1:], np.full(n, y1 - y)], np.c_[s[:-1], np.full(n, y1 - y)]], 1)
                        G.b(barva, druh).ctyrky(*(np.c_[q[:, 0], np.full(n, h), q[:, 1]] for q, h in ((a, y0), (b, y0), (b, y1), (a, y1))), UV)
        for a, b, t in pricky:                           # příčka mezi balkony sahá k zábradlí
            p = shapely.intersection(cele, LineString([a, b]).buffer(.11, cap_style="flat"))
            G.b(BILA, "omitka").deska(do_sceny(p), t - .5, t - .5 - PODLAHY[0])
        return cele.area


if __name__ == "__main__":
    for q in pasy():
        print(q["jm"], round(q["c"] - q["a"], 2), q["y"], [round(v, 1) for v in q["p"].centroid.coords[0]])
    sys.exit(0)
