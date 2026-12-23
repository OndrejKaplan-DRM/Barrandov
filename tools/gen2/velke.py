"""Velké stavby a stěny, kterým dávají vzhled uliční snímky (Panoramax), protože je mapa ani 3D model nepopisují.

Protihlukové stěny u K Barrandovu: hnědá z polí a dvojic žeber (východní strana), světlá z hladkých panelů (západní strana)
a žlabové profily u křižovatky. Velké garáže: šedé s pruhy a pásovými okny, světlé zalomené, cihlově červené s parkovištěm na střeše.
Rozměry jsou odhad z fotografií podle známých výšek (podlaží, svodidlo, auto), poloha a výška ze zaměření.
"""
import pickle

import numpy as np
import shapely

from spolecne import OUT, T, rucni_fasady

DESKA, ZEBRO = (124, 101, 90), (84, 70, 64)               # hnědý beton u K Barrandovu, sRGB
CERVENA, SOKL = (120, 78, 68), (102, 68, 60)             # omítka garáží v Lamačově

def nah(*a):
    v = np.sin(sum(x * k for x, k in zip(a, (12.9898, 78.233, 37.719)))) * 43758.5453
    return float(v - np.floor(v))


def osa(P):
    """Lomená čára podle délky: (délka, bod(u), směr(u))."""
    P = np.asarray(P, float)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]

    def bod(u):
        return np.stack([np.interp(u, L, P[:, 0]), np.interp(u, L, P[:, 1])], -1)

    def smer(u):
        d = bod(np.minimum(u + .4, L[-1])) - bod(np.maximum(u - .4, 0))
        return d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)
    return float(L[-1]), bod, smer


def pole(S, P, delka, h, zaokr=.25):
    """Rozdělí stěnu na pole se stupňovitou korunou: (u0, u1, pata, vršek)."""
    L, bod, smer = osa(P)
    n = max(1, int(round(L / delka)))
    for i in range(n):
        u = np.linspace(i * L / n, (i + 1) * L / n, 5)
        y = S.zem(*bod(u).T) + .1
        yield i, u[0], u[-1], float(y.min()) - .4, np.ceil((float(y.max()) + h) / zaokr) * zaokr, bod, smer


def hneda(S, P, h):
    """Pole 2,6 m a dvojice předsazených žeber, žebra o kus výš než pole."""
    for i, a, b, y0, y1, bod, smer in pole(S, P, 4.4, h):
        A, B = bod(np.array([a, b]))
        t = .92 + .16 * nah(i, h)
        S.zed(np.array([A, B]), np.full(2, y0), np.full(2, y1), .18, tuple(int(c * t) for c in DESKA), "beton", rimsa=False)
        S.G.b(ZEBRO, "beton")
        for u in (a + .66 * (b - a), a + .89 * (b - a)):
            c, d = bod(u), smer(u)
            S.G.kvadr([c[0], y0, c[1]], d, .56, y1 - y0 + .16 + .12 * nah(i, u), .66)


def svetla(S, P, h):
    """Hladké světlé panely 4 m se spárami, šedý pruh v horní třetině."""
    for i, a, b, y0, y1, bod, smer in pole(S, P, 4., h, .5):
        A, B = bod(np.array([a + .02, b - .02]))
        t = .95 + .1 * nah(i, h, 3)
        S.zed(np.array([A, B]), np.full(2, y0), np.full(2, y1), .22, (int(198 * t), int(196 * t), int(183 * t)), "beton", rimsa=False)
        d = smer((a + b) / 2)
        n = np.array([-d[1], d[0]])
        y = y1 - h * .42
        for s in (1, -1):
            q = [(A, y - .32), (B, y - .32), (B, y), (A, y)][::s]
            S.G.b((168, 166, 158), "beton").ctyr(*([p[0] + n[0] * s * .122, v, p[1] + n[1] * s * .122] for p, v in q[::-1]))
        with S.zblizka():
            for u in (a, (a + b) / 2):                   # spára panelů
                c = bod(u)
                S.G.b((118, 116, 108), "beton").kvadr([c[0], y0, c[1]], d, .035, y1 - y0 - .02, .232)


def zlaby(S, P, h):
    """Vysoké betonové U profily střídavé výšky, vyduté ke křižovatce."""
    for i, a, b, y0, y1, bod, smer in pole(S, P, 1.75, h, .1):
        d = smer((a + b) / 2)
        n = np.array([-d[1], d[0]])
        c = bod((a + b) / 2)
        w = b - a
        y = y1 + (0, .3, .55, .2, .7, .4)[i % 6]
        prof = [(-w / 2, 0.), (-w / 2 + .18, .55), (w / 2 - .18, .55), (w / 2, 0.), (w / 2 - .18, -.12), (-w / 2 + .18, -.12)]
        Q = np.array([c + d * u + n * v for u, v in prof])
        if shapely.Polygon(Q).exterior.is_ccw:
            Q = Q[::-1]
        t = .94 + .12 * nah(i, 5)
        S.G.b((int(204 * t), int(204 * t), int(196 * t)), "beton")
        for p, q in zip(Q, np.roll(Q, -1, 0)):
            S.G.ctyr([p[0], y0, p[1]], [q[0], y0, q[1]], [q[0], y, q[1]], [p[0], y, p[1]])
        S.G.deska(shapely.Polygon(Q), y)
    S.prekazka(P, S.zem(*np.asarray(P).T) - 1, S.zem(*np.asarray(P).T) + h)


STENY = {(445, -71): (hneda, 5.2), (566, -299): (hneda, 5.6), (407, -106): (svetla, 4.4), (375, -37): (zlaby, 4.8)}   # začátek stěny: tvar, výška


def podle_snimku(S, P):
    """Protihlukové stěny u K Barrandovu, které mají vlastní tvar. Vrací True, když stěnu postavila."""
    for q, (f, h) in STENY.items():
        if min(np.hypot(*(np.asarray(P[i]) - q)) for i in (0, -1)) < 5 and osa(P)[0] > 20:
            f(S, np.asarray(P), h)
            return True
    return False


class Velke:
    def __init__(self, S, D):
        self.S, self.D, self.G = S, D, S.G
        self.trat = {T["trat"] + 1}

    def steny(self, g, nejmin=1.):
        """Obvodové stěny domu na půdorysu g: (rámec, délka, vršek, terén)."""
        D = self.D
        for i in D.t.query(g.exterior, predicate="dwithin", distance=1.2):
            w = D.w[i]
            m = D.a[i] + D.ex[i] * w["sir"] / 2
            if w["sir"] < nejmin or g.buffer(-1.4).contains(shapely.Point(m)) or not g.buffer(1.4).contains(shapely.Point(m)) or g.buffer(-.2).contains(shapely.Point(m + D.n[i] * 1.6)):
                continue
            yield D.ramec(D.a[i], D.ex[i], D.n[i]), w["sir"], w["y1"], w["g"], D.a[i], D.ex[i], D.n[i]

    def pasy(self, g):
        """Šedé panely, zelené pruhy a pásová okna po podlažích 2,45 m."""
        for A, L, y1, gr, p, ex, n in self.steny(g, 3.):
            V = y1 - gr
            for a, b in ((1.95, 2.6), (4.5, 4.95), (5.3, 5.75), (7.0, 7.45)):
                if b < V - .5:
                    self.D.deska(A, 0, L, y1 - b, y1 - a, .012, (112, 146, 108), "beton")
            for a, b in ((1.15, 1.52), (3.72, 4.12), (6.1, 6.5)):
                if b > V - .8:
                    continue
                self.D.deska(A, .15, L - .15, y1 - b, y1 - a, .014, (44, 50, 54))
                c = p + ex * L / 2 + n * .03
                self.G.b((206, 206, 200), "kov").kvadr([c[0], y1 - b - .07, c[1]], ex, L - .2, .07, .12)
                with self.S.zblizka():
                    for k in range(int(L / 1.25)):
                        u = .2 + k * 1.25
                        self.D.deska(A, u, u + .06, y1 - b, y1 - a, .03, (150, 154, 156), "kov")
            c = p + ex * L / 2
            self.G.b((92, 94, 96), "kov").kvadr([c[0], y1 - .02, c[1]], ex, L + .1, .07, .24)

    def zebra(self, g):
        """Hnědé betonové desky a dvojice žeber jako u protihlukové stěny před nimi."""
        for A, L, y1, gr, p, ex, n in self.steny(g, 3.):
            k = max(1, int(round(L / 4.4)))
            self.G.b(ZEBRO, "beton")
            for i in range(k):
                for f in (.66, .89):
                    c = p + ex * (i + f) * L / k + n * .17
                    self.G.kvadr([c[0], gr - .6, c[1]], ex, .56, y1 - gr + .75 + .12 * nah(i, f), .34)
            c = p + ex * L / 2
            self.G.b((104, 96, 90), "beton").kvadr([c[0], y1 - .02, c[1]], ex, L + .1, .09, .3)

    def ramy(self, g):
        """Parkovací dům Barrandov: bílý betonový skelet, v každém podlaží (2,55 m) modrý parapet a nad ním tmavý otvor se sloupky."""
        for A, L, y1, gr, p, ex, n in self.steny(g, 4.5):
            pole = max(1, int(round(L / 4.8)))
            B = L / pole
            for j in range(int((y1 - gr - .2) // 2.55) + 1):
                hor = y1 - .42 - j * 2.55                # horní hrana otvoru
                if hor - 1.5 < gr + .15:
                    break
                for i in range(pole):
                    a, b = i * B + .17, (i + 1) * B - .17
                    self.D.deska(A, a, b, hor - 1.42, hor, .012, (36, 42, 48))
                    self.D.deska(A, a, b, hor - 1.98, hor - 1.42, .06, (92, 140, 178), "kov")
                    with self.S.zblizka():
                        for u in np.arange(a + .9, b - .3, .92):
                            self.D.deska(A, u, u + .05, hor - 1.42, hor, .03, (176, 180, 182), "kov")
                c = p + ex * L / 2 + n * .06
                self.G.b((206, 205, 198), "beton").kvadr([c[0], hor, c[1]], ex, L, .22, .16)
            for i in range(pole + 1):                    # sloupy skeletu
                c = p + ex * min(max(i * B, .17), L - .17) + n * .05
                self.G.b((206, 205, 198), "beton").kvadr([c[0], gr - .3, c[1]], ex, .34, y1 - gr + .2, .14)

    def strecha(self, g, y):
        """Garáž s parkovištěm na střeše: červené stěny, římsa, tyčové zábradlí mimo vjezd, vrata v čele, čáry stání."""
        S, G = self.S, self.G
        c = shapely.get_coordinates(shapely.simplify(shapely.geometry.polygon.orient(g, -1.), .05).exterior)
        if shapely.Polygon(c).exterior.is_ccw:
            c = c[::-1]                                  # stěny při pohledu zvenku zleva doprava
        for a, b in zip(c[:-1], c[1:]):
            L = float(np.hypot(*(b - a)))
            if L < .15:
                continue
            ex = (b - a) / L
            n = np.array([ex[1], -ex[0]])
            if g.contains(shapely.Point((a + b) / 2 + n * .1)):
                a, b, ex, n = b, a, -ex, -n
            ex = np.array([n[1], -n[0]])
            p = a if (b - a) @ ex > 0 else b
            A = self.D.ramec(p, ex, n)
            u = np.linspace(0, L, max(2, int(L / 2) + 1))
            q = p + ex * u[:, None]
            z = S.zem(*(q + n * 1.3).T)
            vys = y - z                                  # kolik stěny je vidět
            for i in range(len(u) - 1):
                h = vys[i:i + 2]
                if h.max() > .12:
                    G.b(CERVENA, "beton").ctyr(A(u[i], .03, min(z[i], z[i + 1]) - .4), A(u[i + 1], .03, min(z[i], z[i + 1]) - .4), A(u[i + 1], .03, y), A(u[i], .03, y))
                    if h.min() > 1.9:                    # tmavší pás u země
                        G.b(SOKL, "beton").ctyr(A(u[i], .042, z[i] - .3), A(u[i + 1], .042, z[i + 1] - .3), A(u[i + 1], .042, z[i + 1] + .75), A(u[i], .042, z[i] + .75))
            m = vys > .45                                # zábradlí jen tam, kde je pád
            if m.any():
                i0, i1 = int(np.argmax(m)), len(m) - 1 - int(np.argmax(m[::-1]))
                if i1 > i0:
                    r = p + ex * u[i0:i1 + 1, None] - n * .12
                    cc = (r[0] + r[-1]) / 2
                    G.b((178, 176, 170), "beton").kvadr([cc[0], y - .02, cc[1]], ex, u[i1] - u[i0] + .3, .14, .38)
                    S.plot(r, 1.05, "tyce", (104, 72, 64), y=lambda x, z: np.full(np.shape(x), y + .1))
                    S.prekazka(r, y - 4, y + 1.2)
            sk = self.D.skore(p + ex * L / 2, n)
            if 2.6 < L < 30 and vys.min() > 2.2 and sk > 1.:   # vjezd do spodního podlaží
                w = min(5.2, L - .8)
                yz = float(z[len(z) // 2]) + .12
                self.D.vrata(A, L / 2, yz, w, min(2.3, vys.min() - .35), .3)
        # dvě podélné čáry oddělující stání od jízdního pruhu
        r = shapely.get_coordinates(g.minimum_rotated_rectangle)[:4]
        e0, e1 = r[1] - r[0], r[2] - r[1]
        if np.hypot(*e0) < np.hypot(*e1):
            r, e0, e1 = np.roll(r, -1, 0), e1, -e0
        L, Wd = np.hypot(*e0), np.hypot(*e1)
        ex, n = e0 / L, e1 / Wd
        with S.zblizka():
            for v in (5.6, Wd - 7.2):
                l = shapely.LineString([r[0] + n * v, r[1] + n * v]).buffer(.05, cap_style="flat").intersection(g.buffer(-.6))
                G.b((190, 190, 186), "hladka").deska(l, y + .135)

    def membrana(self, g):
        """Textilní plachta napnutá na stožárech: tvar z výškového modelu povrchu, vršky stožárů jsou místní maxima."""
        from scipy.spatial import Delaunay, cKDTree
        from zdroje import Zdroje
        S, G, Z = self.S, self.G, Zdroje()
        g = g.simplify(.08)
        x0, z0, x1, z1 = g.bounds
        q = np.stack(np.meshgrid(np.arange(x0, x1, .8), np.arange(z0, z1, .8)), -1).reshape(-1, 2)
        q[::2] += .2
        q = q[shapely.contains_xy(g.buffer(-.55), q[:, 0], q[:, 1])]
        h = np.max([Z.vyska(q[:, 0] + a, q[:, 1] + b, True) for a, b in ((0, 0), (.3, 0), (0, .3))], 0)
        t = cKDTree(q)
        med = np.array([np.median(h[i]) for i in t.query_ball_point(q, 2.4)])
        h = np.clip(np.where(np.abs(h - med) > 2.2, med, h), np.percentile(med, 5) - .3, np.median(h) + 3.2)
        for _ in range(3):
            h = np.array([.45 * h[k] + .55 * h[i].mean() for k, i in enumerate(t.query_ball_point(q, 1.3))])
        okraj = shapely.get_coordinates(shapely.segmentize(g.exterior, .8))[:-1]
        d, i = t.query(okraj, k=4)
        ho = (h[i] / (d + .2)).sum(1) / (1 / (d + .2)).sum(1) - .22
        P = np.r_[np.c_[q[:, 0], h, q[:, 1]], np.c_[okraj[:, 0], ho, okraj[:, 1]]]
        T = Delaunay(P[:, [0, 2]]).simplices
        c = P[T][:, :, [0, 2]].mean(1)
        T = T[shapely.contains_xy(g, c[:, 0], c[:, 1])]
        n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        T[n[:, 1] < 0] = T[n[:, 1] < 0][:, ::-1]
        n[n[:, 1] < 0] *= -1
        N = np.zeros_like(P)
        for k in range(3):
            np.add.at(N, T[:, k], n)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        G.b((238, 238, 234), "hladka").pridej(P, P[:, [0, 2]], N, T)
        G.sv = 200
        G.b((206, 203, 194), "hladka").pridej(P - [0, .015, 0], P[:, [0, 2]], -N, T[:, ::-1])
        G.sv = 255
        k0 = len(q)
        G.b((222, 224, 226), "kov").trubka(np.r_[P[k0:], P[k0:k0 + 1]], .055, 6)
        MODRA = (52, 92, 156)
        zem = lambda p: float(S.zem(np.array([p[0]]), np.array([p[1]]))[0])
        vrch = [k for k, i in enumerate(t.query_ball_point(q, 3.2)) if h[k] >= h[i].max() - 1e-9 and h[k] > np.median(h) + .5]
        for k in vrch:                                   # stožáry pod špičkami
            y = zem(q[k])
            G.b(MODRA, "kov").trubka([[q[k, 0], y - .2, q[k, 1]], [q[k, 0], h[k] + .35, q[k, 1]]], .11, 8)
            S.prekazka(np.array([q[k] - .12, q[k] + .12]), y - 1, y + 4)
        e = osa(np.r_[okraj, okraj[:1]])
        for u in np.arange(3., e[0] - 1, 7.5):           # krajní vzpěry šikmo ven
            p, sm = e[1](u), e[2](u)
            v = np.array([-sm[1], sm[0]])
            v = -v if g.contains(shapely.Point(p + v * .3)) else v
            y = float(np.interp(0, [0], [P[k0 + int(np.argmin(np.hypot(*(okraj - p).T))), 1]]))
            b = p + v * 1.5
            if self.D.tr[int((b[1] + 1536) * 2), int((b[0] + 2048) * 2)] in self.trat:
                continue
            G.b(MODRA, "kov").trubka([[b[0], zem(b) - .2, b[1]], [p[0], y + .3, p[1]]], .08, 7)
        print("  membrána", round(g.area), "m2, výška", round(float(h.min()), 1), "až", round(float(h.max()), 1), "stožárů", len(vrch))

    def vse(self):
        with open(OUT + "uzly/reseni.pkl", "rb") as f:
            st = {s["id"]: s["y"] for s in pickle.load(f).get("strechy", ())}
        n = 0
        for i, druh, g in rucni_fasady():
            self.strecha(g, st[i]) if druh == "strecha" else getattr(self, druh)(g)
            n += 1
        print("velké stavby podle snímků", n)
