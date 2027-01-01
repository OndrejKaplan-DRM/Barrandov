"""Společné nástroje staveb: stavebnice G, výška terénu, osa trati, zdi, ploty, zábradlí, překážky a pochozí plochy pro chodce."""
import numpy as np
import shapely
from shapely.geometry import LineString
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d

from spolecne import OUT, X0, Z0, vystup
from stavitel import Stavitel

W = "/home/claude/barrandov/web/data/"
H = np.load(OUT + "vyska.npy", mmap_mode="r")
G = Stavitel()
CEDULE = []
ZDI = []                                                 # všechny zdi pro kontrolu, že je terén neprotíná (tools/sondy/zuby.py)
POCH = []                                                # pochozí plochy nad zemí: trojúhelníky (x, y, z)
KOL = []                                                 # překážky pro chodce: úsečky (x0, z0, x1, z1, od, do)



def prekazka(P, y0, y1):
    P = np.asarray(P, float)
    y0, y1 = np.broadcast_to(y0, len(P)), np.broadcast_to(y1, len(P))
    KOL.append(np.c_[P[:-1], P[1:], np.minimum(y0[:-1], y0[1:]), np.maximum(y1[:-1], y1[1:])])


def pochozi(poly, y):
    """Přidá vršek plochy mezi místa, po kterých se dá chodit."""
    for q in shapely.get_parts(poly):
        if q.geom_type != "Polygon" or q.area < .05:
            continue
        a = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.set_precision(q, .005)))).reshape(-1, 4, 2)[:, :3]
        v = a.reshape(-1, 2)
        POCH.append(np.c_[v[:, 0], y(v[:, 0], v[:, 1]), v[:, 1]].reshape(-1, 3, 3))


def koruna(P, v, stupne=False, tol=.22):
    """Horní hrana zdi bez chvění: lomená čára, u vysokých prefabrikovaných zdí stupně po panelech."""
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    k = 3 if len(v) > 4 else 1
    w = np.array([v[max(0, i - k // 2):i + k // 2 + 1].max() for i in range(len(v))])
    c = np.array(LineString(np.c_[L, w]).simplify(tol).coords) if len(v) > 2 else np.c_[L, w]
    y = np.interp(L, c[:, 0], c[:, 1])
    if stupne and L[-1] > 12:
        n = max(1, int(round(L[-1] / 5.)))
        j = np.minimum((L / L[-1] * n).astype(int), n - 1)
        y = np.array([y[j == q].max() if (j == q).any() else 0 for q in range(n)])[j]
    return y


def rovna_koruna(P, v):
    """Koruna betonové zdi: vodorovná, nebo z několika rovných úseků; chvění výškopisu u svislé stěny se nepřenáší."""
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if len(v) < 3 or np.ptp(v) < .3:
        return np.full(len(v), float(np.percentile(v, 80)))
    r = np.pad(v, 2, mode="edge")
    m = np.median(np.stack([r[i:len(r) - 4 + i] for i in range(5)]), 0)
    c = np.array(LineString(np.c_[L, m]).simplify(.38).coords)
    y = np.interp(L, c[:, 0], c[:, 1])
    return y + max(0., float(np.percentile(v - y, 85)))


UZKE = []


def zem(x, z):
    """Výška země; na tělese opěrné zdi a na rampě mezi zdmi její přesná výška (tools/uzly/uzke.py), ne metrový výškopis."""
    y = zem_pole(x, z)
    if not UZKE:
        import teren
        P = teren.uzke_pruhy()
        UZKE.append((P, shapely.STRtree([p["g"].buffer(.12) for p in P])) if P else (P, None))
    P, t = UZKE[0]
    if t is None:
        return y
    i, j = t.query(np.atleast_1d(shapely.points(x, z)), predicate="within")
    if len(i):
        y, X, Z_ = np.array(y, float), np.broadcast_to(x, np.shape(y)), np.broadcast_to(z, np.shape(y))
        v = y.reshape(-1)
        for k in np.unique(j):
            m = i[j == k]
            v[m] = teren_vzorky(P[k], X.reshape(-1)[m], Z_.reshape(-1)[m])
        y = v.reshape(np.shape(y))
    return y


def teren_vzorky(p, x, z):
    import uzke
    return uzke.vzorky(p, x, z)


def zem_pole(x, z):
    a = np.clip(np.asarray(x, float) - X0 - .5, 0, H.shape[1] - 1.001)
    b = np.clip(np.asarray(z, float) - Z0 - .5, 0, H.shape[0] - 1.001)
    i, j = a.astype(int), b.astype(int)
    f, g = a - i, b - j
    return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g


class Trat:
    """Dvoukolejná trať: osa A, B v souřadnicích staničení A; e = metry doprava od koleje A."""

    def __init__(self):
        o = vystup("osy.pkl")
        self.o = o
        A, B = o["A"], o["B"]
        self.s = np.arange(0, A["s"][-1] - .5, 1.)
        self.P = np.c_[np.interp(self.s, A["s"], A["P"][:, 0]), np.interp(self.s, A["s"], A["P"][:, 1])]
        t = np.gradient(gaussian_filter1d(self.P, 1.5, axis=0, mode="nearest"), axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        self.t = t
        self.n = np.c_[-t[:, 1], t[:, 0]]
        self.y = np.interp(self.s, A["s"], A["y"]) + .10  # temeno kolejnice
        self.typ = np.array([str(x) for x in A["t"]])[np.clip(np.searchsorted(A["s"], self.s), 0, len(A["s"]) - 1)]
        sb = np.arange(0, B["s"][-1], .5)
        Pb = np.c_[np.interp(sb, B["s"], B["P"][:, 0]), np.interp(sb, B["s"], B["P"][:, 1])]
        d, i = cKDTree(Pb).query(self.P)
        self.eb = np.where(d < 14, ((Pb[i] - self.P) * self.n).sum(1), -3.)
        self.eb = gaussian_filter1d(self.eb, 2, mode="nearest")
        self.sb = sb[i]
        self.stops = dict(zip(A["names"], A["stops"]))
        self.stopsB = dict(zip(B["names"], np.interp(B["stops"], sb[i][::-1], self.s[::-1]) if False else [self.s[np.argmin(np.abs(sb[i] - v))] for v in B["stops"]]))

    def i(self, s):
        return np.clip(np.round(np.asarray(s)).astype(int), 0, len(self.s) - 1)

    def bod(self, s, e, h=0.):
        """Body (x, y, z) na staničení s, stranově e, výška h nad kolejnicí."""
        s = np.asarray(s, float)
        q = lambda a: np.interp(s, self.s, a)
        return np.stack([q(self.P[:, 0]) + q(self.n[:, 0]) * e, q(self.y) + h, q(self.P[:, 1]) + q(self.n[:, 1]) * e], -1)

    def osa(self, s0, s1, krok=1.):
        s = np.arange(s0, s1 + 1e-6, krok)
        return s, self.bod(s, 0.), np.c_[np.interp(s, self.s, self.n[:, 0]), np.interp(s, self.s, self.n[:, 1])]

    def stan(self, p):
        """Staničení a stranová poloha bodu (x, z)."""
        d = np.hypot(*(self.P - np.asarray(p)).T)
        i = int(np.argmin(d))
        return float(self.s[i]), float((np.asarray(p) - self.P[i]) @ self.n[i]), float(d[i])


class zblizka:
    """Prvky vyrobené uvnitř bloku se kreslí jen do několika set metrů."""

    def __init__(self, z=True):
        self.z = z

    def __enter__(self):
        self.p, G.blizko = G.blizko, self.z

    def __exit__(self, *a):
        G.blizko = self.p


def zabradli_trubky(P, h=1.0, barva=(120, 126, 130), krok=2.0, hor=2, r=.024, y=None):
    """Trubkové zábradlí: sloupky a vodorovné tyče podél čáry (x, z)."""
    with zblizka():
        l = LineString(P)
        if l.length < .4:
            return
        n = max(1, int(round(l.length / krok)))
        Q = shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(0, l.length, n + 1)))
        Y = (zem(Q[:, 0], Q[:, 1]) + .10) if y is None else y(Q[:, 0], Q[:, 1])
        prekazka(Q, Y - .2, Y + h)
        G.b(barva, "kov")
        for q, yy in zip(Q, Y):
            G.trubka([[q[0], yy - .1, q[1]], [q[0], yy + h, q[1]]], r * 1.1, 6)
        for k in range(hor):
            hh = h * (1 - k * .45)
            G.trubka(np.c_[Q[:, 0], Y + hh, Q[:, 1]], r, 6)


def plot(P, h, druh="pletivo", barva=(96, 110, 100), y=None, sloupky=True):
    """Plot nebo tyčové zábradlí jako svislý pás s průhledným vzorem + sloupky."""
    with zblizka():
        l = LineString(P)
        if l.length < .3:
            return
        n = max(1, int(np.ceil(l.length / 2.5)))
        Q = shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(0, l.length, n + 1)))
        Y = (zem(Q[:, 0], Q[:, 1]) + .10) if y is None else y(Q[:, 0], Q[:, 1])
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
        a, b = np.c_[Q[:, 0], Y + .04, Q[:, 1]], np.c_[Q[:, 0], Y + h, Q[:, 1]]
        prekazka(Q, Y - .2, Y + h)
        G.b(barva, druh)
        z = np.zeros(n)
        G.ctyrky(a[:-1], a[1:], b[1:], b[:-1], np.stack([np.c_[L[:-1], z + h], np.c_[L[1:], z + h], np.c_[L[1:], z], np.c_[L[:-1], z]], 1))
        if sloupky:
            G.b(barva, "kov")
            for q, yy in zip(Q, Y):
                G.trubka([[q[0], yy - .2, q[1]], [q[0], yy + h + .03, q[1]]], .025, 5)


def zed(P, dole, nahore, tl=.3, barva=(168, 164, 156), druh="beton", rimsa=True):
    """Zeď mezi dolní a horní výškou (pole pro body P)."""
    P = np.asarray(P, float)
    ZDI.append((P, np.broadcast_to(dole, len(P)).astype(float), np.broadcast_to(nahore, len(P)).astype(float), druh))
    prekazka(P, dole, nahore)
    d = np.gradient(P, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    n = np.c_[-d[:, 1], d[:, 0]]
    a, b = P + n * tl / 2, P - n * tl / 2
    A0, A1, B0, B1 = np.c_[a[:, 0], dole, a[:, 1]], np.c_[a[:, 0], nahore, a[:, 1]], np.c_[b[:, 0], dole, b[:, 1]], np.c_[b[:, 0], nahore, b[:, 1]]
    G.b(barva, druh)
    G.ctyrky(A0[1:], A0[:-1], A1[:-1], A1[1:])
    G.ctyrky(B0[:-1], B0[1:], B1[1:], B1[:-1])
    if rimsa:
        G.b(tuple(min(255, c + 14) for c in barva), "beton")
        a, b = P + n * (tl / 2 + .04), P - n * (tl / 2 + .04)
        C0, C1, D0, D1 = np.c_[a[:, 0], nahore, a[:, 1]], np.c_[a[:, 0], nahore + .1, a[:, 1]], np.c_[b[:, 0], nahore, b[:, 1]], np.c_[b[:, 0], nahore + .1, b[:, 1]]
        G.ctyrky(C0[1:], C0[:-1], C1[:-1], C1[1:])
        G.ctyrky(D0[:-1], D0[1:], D1[1:], D1[:-1])
        G.ctyrky(C1[1:], C1[:-1], D1[:-1], D1[1:])
    else:
        G.ctyrky(A1[1:], A1[:-1], B1[:-1], B1[1:])
    for i, s in ((0, -1), (len(P) - 1, 1)):
        q = [A0[i], B0[i], B1[i], A1[i]]
        G.ctyr(*(q if s > 0 else q[::-1]))


def useky(b):
    """Souvislé úseky stejné hodnoty: od, do, hodnota."""
    z = np.r_[0, np.flatnonzero(np.diff(np.asarray(b, int))) + 1, len(b)]
    return [(a, c, bool(b[a])) for a, c in zip(z[:-1], z[1:])]
UZ = {}
