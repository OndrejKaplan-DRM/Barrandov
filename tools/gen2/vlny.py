"""Obytný dům s vlnitými balkony po celém severním průčelí (842, -243).

3D model města má jen obrys střechy, tedy kraj balkonů, a stěnu pod ním až k zemi: z údolí hladká bílá zeď. Skutečnost je odečtená z fotogrammetrie
s metrovou mřížkou: podlahy po 3,02 m, vlnité desky se zábradlím z tahokovu, za nimi pilovitě lámaná stěna s francouzskými okny, příčky po 8,2 m.
Lámaná stěna jsou pásy pro pasy.py (vlastní okna, záclony, světla), desky, zábradlí a příčky kreslí stavby.py.
"""
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

DUM = 332821
VLNA = np.array([[800 + float(a), -250 + float(b)] for a, b in (r.split(",") for r in (     # kraj balkonů od východního rohu k západnímu, 5 cm
    "70.99,-0.96 71.21,-1.67 71.33,-2.48 71.34,-3.37 71.25,-4.03 70.85,-5.30 70.30,-6.27 70.04,-6.55 69.36,-6.90 68.98,-6.97 68.58,-6.93 67.40,-6.60 66.35,-5.98 64.68,-4.35 "
    "63.93,-3.45 62.70,-2.44 62.18,-2.19 61.51,-2.18 60.41,-2.70 59.89,-2.84 58.82,-2.88 58.30,-2.78 57.79,-2.61 56.75,-1.95 55.06,-0.45 54.57,-0.28 54.02,-0.39 53.19,-1.16 "
    "52.46,-1.66 51.50,-1.91 50.51,-1.83 50.04,-1.68 49.19,-1.16 47.85,0.67 47.29,1.17 46.84,1.38 45.93,1.54 45.47,1.50 44.66,1.16 44.13,1.10 43.08,1.21 42.10,1.63 40.83,2.91 "
    "40.62,2.97 40.29,2.91 40.12,2.51 39.62,1.99 38.95,1.74 38.24,1.80 37.01,2.54 36.61,2.68 35.78,2.71 34.80,2.50 34.40,2.53 34.03,2.64 33.41,3.06 32.65,4.31 32.21,4.87 "
    "31.38,5.30 30.36,5.48 29.84,5.45 29.11,5.18 28.59,5.11 27.55,5.20 26.59,5.60 25.35,6.60 24.89,6.87 23.93,7.16 23.42,7.19 22.89,7.03 21.68,6.20 21.35,6.05 20.37,5.93 "
    "19.39,6.12 18.52,6.62 17.74,7.72 17.09,8.17 16.29,8.32 15.92,8.28 15.22,7.99 14.56,7.93 13.73,8.14 13.04,8.63 12.29,9.71 11.41,10.43 10.37,10.86 8.43,11.14 7.79,11.42 "
    "6.89,12.09 6.21,12.99 6.04,13.56 6.04,14.22 6.20,14.81 6.40,15.18 6.92,15.73 7.52,16.21 8.86,16.96").split())])
_A = np.radians(342)
STRED, EX, EV = np.array([842., -246.]), np.array([-np.cos(_A), -np.sin(_A)]), np.array([np.sin(_A), -np.cos(_A)])      # u doprava při pohledu ze severu, v ven z domu
P = 3.02
PODLAHY = (-4.25, -1.25, 1.8, 4.82, 7.85, 10.88, 13.9, 16.9)
# rohy pily (u, v), od nich na východ ustupuje příčka 2,3 m a začíná stěna dalšího bytu
ROHY = ((-28.3, -1.1), (-20.3, -1.1), (-12.8, -.4), (-4.5, .2), (3.5, 2.2), (11.8, 1.45), (20., 2.6), (28.3, 3.2))
KROK = np.array([-.56, -2.23])
KONEC, VYCHOD, ZAPAD = (35.9, 1.2), (-29.1, -4.2), (34.27, -2.98)
# okna v bytech mezi příčkami (u od, u do)
OKNA = (((-27.5, -25.), (-23., -21.4)), ((-19.5, -16.2), (-15.5, -13.8)), ((-11.8, -8.), (-7.2, -6.)), ((-3.8, 0.), (.7, 2.2)),
        ((4.2, 5.6), (6.5, 10.8)), ((12.4, 17.),), ((21., 23.5), (24.1, 26.6)), ((31., 34.6),))
SEKCE = ((-40., -12.8, 11.), (-12.8, 3.5, 14.1), (3.5, 20., 16.9), (20., 45., 20.1))      # u od, u do, výška střechy
BILA, TAHOKOV, SOKL = (232, 232, 228), (150, 154, 158), (138, 140, 141)
OMITKA = (.74, .74, .72)


def xz(q):
    q = np.asarray(q, float)
    return STRED + q[..., :1] * EX + q[..., 1:] * EV


def uv(q):
    q = np.asarray(q, float) - STRED
    return np.stack([q @ EX, q @ EV], -1)


def vrch(u):
    return next(t for a, b, t in SEKCE if a <= u < b)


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
        A, B = xz(a), xz(b)
        e = (B - A) / np.hypot(*(B - A))                 # při pohledu zvenku doprava: ze severu je vpravo západ
        n = np.array([-e[1], e[0]])
        if n @ EV < 0 and jm.startswith("byt"):
            raise ValueError("lámaná stěna míří do domu")
        q = Polygon([A - n * .5, B - n * .5, B, A])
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
    niz = PODLAHY[::-1]
    # jižní strana: pilovité výklenky s balkony, prosklená schodiště a slepé pilíře
    out[DUM, 3] = dict(st, yp=1., rezy=(5.5,), okna=_rada([(2.1, 3.8)], niz[1:7], 17.9) + _rada([(5.6, 7.5)], (13.9,), 17.9, .3, 2.6), lod=[(4., 7.6, 2, 7, BILA_L)])
    out[DUM, 2] = dict(st, yp=1., rezy=(5.5,), okna=_rada([(5.7, 7.4)], (13.9,), 17.9), lod=[(4.2, 7.6, 2, 7, BILA_L)])
    out[DUM, 4] = dict(st, yp=1., rezy=(), okna=[], lod=[(4., 7.3, 1, 6, BILA_L)])
    out[DUM, 5] = dict(st, yp=.92, rezy=(), okna=[], lod=[(4., 7.3, 1, 6, BILA_L)])
    out[DUM, 6] = dict(st, yp=.82, rezy=(), okna=_rada([(2., 3.9)], (-4.25,), 11.7), lod=[(4.2, 7.6, 1, 5, BILA_L)])
    out[DUM, 8] = dict(st, yp=.78, rezy=(), okna=[], lod=[(.1, 3.4, 1, 7, BILA_L)])
    out[DUM, 10] = dict(st, yp=.78, rezy=(), okna=_rada([(.6, 3.)], niz[:-1], 20.7, .3, 2.75), lod=[])
    out[DUM, 12] = dict(st, yp=.7, rezy=(), okna=_rada([(.5, 2.9)], niz[3:], 14.6, .3, 2.75), lod=[])
    out[DUM, 0] = dict(st, yp=.78, rezy=(3.75,), okna=_rada([(.5, 2.4), (4., 5.9)], niz[1:], 20.7, .5, 2.5) + _rada([(1.5, 3.4)], (16.9,), 20.7, .5, 2.5), lod=[])
    out[DUM, 1] = dict(st, yp=.82, rezy=(), okna=_rada([(1.5, 4.), (5.4, 7.2), (8.9, 10.7)], niz[3:], 11.7, .6, 2.5), lod=[])
    for i in (7, 9, 11):                                 # slepé pilíře
        out[DUM, i] = dict(st, yp=1., rezy=(), okna=[], lod=[])
    return out


BILA_L = (.72, .72, .70)                                 # plné bílé zábradlí balkonů


class Vlny:
    """Vlnité desky, zábradlí, příčky a sokl (volá stavby.py)."""

    def __init__(self, S):
        self.G = S.G

    def vse(self):
        G = self.G
        lom = [np.array(VYCHOD)] + [q for _, a, b, *_ in steny()[1:-1] for q in (a, b)] + [np.array(ZAPAD)]
        W = uv(VLNA)
        cele = shapely.make_valid(Polygon(np.concatenate([W, np.array(lom)[::-1]])))
        cele = max((g for g in shapely.get_parts(cele) if g.geom_type == "Polygon"), key=lambda g: g.area)
        do_sceny = lambda g: shapely.transform(g, xz)
        G.b(SOKL, "beton").deska(do_sceny(cele), PODLAHY[0], 4.)
        kraj = LineString(W)
        for u0, u1, t in SEKCE:
            pruh = shapely.box(u0, -30, u1, 30)
            d = do_sceny(shapely.intersection(cele, pruh))
            G.b(BILA, "omitka").deska(d, t - .02, .5)      # široká bílá římsa kolem střechy
            for y in PODLAHY[1:]:
                if y > t - 2.:
                    continue
                G.b(BILA, "omitka").deska(d, y, .24)
                for g in shapely.get_parts(shapely.intersection(kraj, pruh)):
                    c = xz(np.asarray(g.coords))
                    s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
                    A, C = c[:-1], c[1:]
                    n = len(A)
                    for y0, y1, barva, druh in ((y + .04, y + 1.02, TAHOKOV, "tahokov"), (y + 1., y + 1.06, (196, 198, 200), "kov")):
                        UV = np.stack([np.c_[s[:-1], np.full(n, y0 - y)], np.c_[s[1:], np.full(n, y0 - y)], np.c_[s[1:], np.full(n, y1 - y)], np.c_[s[:-1], np.full(n, y1 - y)]], 1)
                        G.b(barva, druh).ctyrky(np.c_[A[:, 0], np.full(n, y0), A[:, 1]], np.c_[C[:, 0], np.full(n, y0), C[:, 1]], np.c_[C[:, 0], np.full(n, y1), C[:, 1]], np.c_[A[:, 0], np.full(n, y1), A[:, 1]], UV)
        for (u, v), t in ((r, vrch(r[0] + .1)) for r in ROHY[1:]):       # příčka mezi balkony sahá k zábradlí
            p = shapely.intersection(cele, LineString([(u, v - .1), (u + .45, v + 1.9)]).buffer(.11, cap_style="flat"))
            G.b(BILA, "omitka").deska(do_sceny(p), t - .5, t - .5 - PODLAHY[0])
        return round(cele.area), "m2 balkonů na patro"


if __name__ == "__main__":
    for q in pasy():
        print(q["jm"], round(q["c"] - q["a"], 2), q["y"], [round(v, 1) for v in q["p"].centroid.coords[0]])
    sys.exit(0)
