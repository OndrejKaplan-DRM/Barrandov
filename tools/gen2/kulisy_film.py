"""Filmové kulisy v areálu ateliérů: městečko s hradbami, hradem a hrázděnými domky a kus městské ulice z průčelí.

Výškový model tu ukazuje klikaté hřbety, které přepočet stromů bral jako koruny. Půdorysy jsou z tabulek v kulisy_data.py, výšky hřebenů, okapů, zdí a věží
z měření; tvary, okna a trámy jsou vlastní. Za průčelími stojí lešení, protože je to kulisa.
"""
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon

import kulisy_data as D
from spolecne import X0, Z0

STRECHA = dict(R=((166, 84, 58), "cihla"), H=((122, 70, 52), "cihla"), S=((190, 132, 104), "cihla"), G=((112, 107, 100), "drevo"), W=((166, 161, 152), "drevo"), T=((74, 78, 84), "drevo"))
PLECH = dict(P=((126, 134, 140), "kov"), O=((202, 156, 104), "drevo"), B=((230, 230, 226), "hladka"), A=((74, 76, 80), "beton"))
OMITKA = ((208, 194, 166), (196, 178, 148), (216, 208, 190), (182, 164, 136), (200, 186, 170), (188, 168, 128))
MESTO = ((206, 190, 158), (178, 172, 160), (196, 160, 128), (214, 206, 190), (168, 150, 128), (186, 178, 150), (170, 122, 98), (200, 184, 170))
KAMEN, TRAM, TMAVA, LESENI = (164, 155, 138), (76, 57, 42), (36, 39, 43), (112, 108, 102)


def krat(a, b):
    """Svislá složka vektorového součinu dvou vodorovných vektorů."""
    return a[0] * b[1] - a[1] * b[0]


def domy():
    return [(*map(float, r.split()[:-1]), r.split()[-1]) for r in D.DOMY.replace("\n", ";").split(";") if r.strip()]


def obdelnik(x, z, a, b, uhel):
    u = np.radians(uhel)
    e, n = np.array([np.cos(u), np.sin(u)]), np.array([-np.sin(u), np.cos(u)])
    return np.array([[x, z] + e * s * a / 2 + n * t * b / 2 for s, t in ((1, 1), (1, -1), (-1, -1), (-1, 1))]), e, n


def pudorysy():
    """Všechno, co v kulisách stojí: podle toho se tu neberou koruny stromů."""
    o = [Polygon(q).buffer(1) for q in (D.OBLAST, D.OBLAST_ULICE)]
    return shapely.union_all(o)


class Stena:
    """Svislá rovina od a k b; vně je vpravo. Souřadnice u (podél), v (nahoru od y0) a odsazení o (ven)."""

    def __init__(self, G, a, b, y0):
        self.G, self.a, self.y0 = G, np.asarray(a, float), y0
        self.L = float(np.hypot(*(np.asarray(b) - a)))
        self.d = (np.asarray(b) - a) / max(self.L, 1e-6)
        self.n = np.array([-self.d[1], self.d[0]])

    def bod(self, u, v, o=0.):
        p = self.a + self.d * u + self.n * o
        return [p[0], self.y0 + v, p[1]]

    def obd(self, u0, u1, v0, v1, o=0.):
        self.G.ctyr(self.bod(u0, v0, o), self.bod(u1, v0, o), self.bod(u1, v1, o), self.bod(u0, v1, o))

    def sikmo(self, u0, v0, u1, v1, w, o):
        l = np.hypot(u1 - u0, v1 - v0)
        a, b = -(v1 - v0) / l * w / 2, (u1 - u0) / l * w / 2
        self.G.ctyr(self.bod(u0 - a, v0 - b, o), self.bod(u1 - a, v1 - b, o), self.bod(u1 + a, v1 + b, o), self.bod(u0 + a, v0 + b, o))

    def okno(self, u, v, w, h, ram=TRAM, sklo=TMAVA, pricka=True):
        self.G.b(ram, "drevo")
        self.obd(u - w / 2 - .08, u + w / 2 + .08, v - .08, v + h + .08, .03)
        self.G.b(sklo, "hladka")
        for a, b in (((-w / 2, -.025), (.025, w / 2)) if pricka else ((-w / 2, w / 2),)):
            self.obd(u + a, u + b, v, v + h, .045)

    def dvere(self, u, w=.95, h=1.95, barva=(92, 66, 46)):
        self.G.b(TRAM, "drevo")
        self.obd(u - w / 2 - .1, u + w / 2 + .1, 0, h + .12, .03)
        self.G.b(barva, "drevo")
        self.obd(u - w / 2, u + w / 2, 0, h, .045)


class Kulisy:
    def __init__(self, S):
        from domy_dnes import povrch
        H, T = povrch()
        self.S, self.G, self.V, self.r = S, S.G, H - T, np.random.default_rng(5)

    # --- měření ---
    def v(self, P, q=85):
        P = np.atleast_2d(np.asarray(P, float))
        i, j = ((P[:, 0] - X0) * 2).astype(int), ((P[:, 1] - Z0) * 2).astype(int)
        return float(np.percentile(self.V[j, i], q))

    def podel(self, P, krok=.5, stranou=(0.,), q=85):
        P = np.asarray(P, float)
        l = LineString(P)
        s = np.arange(krok / 2, l.length, krok)
        X = shapely.get_coordinates(shapely.line_interpolate_point(l, s))
        d = np.gradient(X, axis=0) if len(X) > 1 else (P[-1] - P[0])[None]
        d = d / np.maximum(np.hypot(*d.T)[:, None], 1e-6)
        n = np.c_[-d[:, 1], d[:, 0]]
        return self.v(np.concatenate([X + n * o for o in stranou]), q)

    def zem(self, *P):
        P = np.array(P, float)
        return np.asarray(self.S.zem(P[:, 0], P[:, 1]), float)

    # --- domky ---
    def dum(self, x1, z1, x2, z2, wl, wr, b):
        r = self.r
        p, q = np.array([x1, z1]), np.array([x2, z2])
        L = float(np.hypot(*(q - p)))
        d = (q - p) / L
        n = np.array([-d[1], d[0]])
        A, B, C, E = p - n * wl, q - n * wl, q + n * wr, p + n * wr
        g = self.zem(A, B, C, E)
        y0, zak = float(g.min()) - .3, float(g.mean())
        hr = max(self.podel([p, q], stranou=(-.25, 0, .25)), 3.2)
        ok = lambda w, s: hr - .1 if w < .6 else float(np.clip(self.podel([p + n * s * (w - .5), q + n * s * (w - .5)], q=50), max(2., hr - 1.2 * w), hr - .38 * w))
        hl, hp = ok(wl, -1), ok(wr, 1)
        yr, yl, yp = zak + hr, zak + hl, zak + hp
        barva = OMITKA[r.integers(len(OMITKA))]
        hrazdeny = r.random() < .62
        self.S.prekazka(np.array([A, B, C, E, A]), -300., 900.)
        G = self.G
        S = [Stena(G, E, C, y0), Stena(G, B, A, y0), Stena(G, C, B, y0), Stena(G, A, E, y0)]      # vpravo, vlevo, štít u q, štít u p
        G.b(barva, "omitka")
        for s, y in ((S[0], yp), (S[1], yl)):
            s.obd(0, s.L, 0, y - y0)
        for s, e, ya, yb in ((S[2], q, yp, yl), (S[3], p, yl, yp)):
            G.ctyr(s.bod(0, 0), s.bod(s.L, 0), s.bod(s.L, yb - y0), s.bod(0, ya - y0))
            G.ctyr(s.bod(0, ya - y0), s.bod(s.L, yb - y0), [e[0], yr, e[1]], [e[0], yr, e[1]])
        # střecha s přesahem a spodní stranou
        G.b(*STRECHA[b])
        P1, P2 = p - d * .28, q + d * .28
        for s, w, y in ((1, wr, yp), (-1, wl, yl)):
            sk = (yr - y) / max(w, .1)
            pr = .28 if w > .6 else .05
            a, c = P1 + n * s * (w + pr), P2 + n * s * (w + pr)
            ye = y - sk * pr + .05
            Q = [[a[0], ye, a[1]], [c[0], ye, c[1]], [P2[0], yr + .06, P2[1]], [P1[0], yr + .06, P1[1]]]
            Q = Q if s > 0 else [Q[1], Q[0], Q[3], Q[2]]
            G.ctyr(*Q)
            G.ctyr(*[[x, y_ - .1, z] for x, y_, z in Q[::-1]])
            if w > .6:
                G.ctyr([Q[0][0], ye - .1, Q[0][2]], [Q[1][0], ye - .1, Q[1][2]], Q[1], Q[0])
        with self.S.zblizka():
            for k, (s, ya, yb) in enumerate(((S[0], yp, yp), (S[1], yl, yl), (S[2], yp, yl), (S[3], yl, yp))):
                h = min(ya, yb) - y0
                if s.L < 1.6 or h < 1.9:
                    continue
                self.hrazdeni(s, h) if hrazdeny else self.sokl(s)
                m = max(1, int((s.L - .6) / 1.9))
                pat = [1.15] + [2.75 + .3] * (h > 4.3) + [5.3] * (h > 6.8)
                dv = r.integers(m) if k >= 2 or s.L > 5 else -1
                for i in range(m):
                    u = s.L * (i + .5) / m
                    if i == dv:
                        s.dvere(u, h=min(1.95, h - .35))
                    for f, v in enumerate(pat):
                        if (i != dv or f) and v + .95 < h and r.random() < .8:
                            s.okno(u, v, .62, .8)
                if k >= 2 and yr - y0 - h > 1.5:             # okénko ve štítu
                    u = float(np.dot((p if k == 3 else q) - s.a, s.d))
                    s.okno(u, h + .25, .5, .6, pricka=False)

    def hrazdeni(self, s, h):
        self.G.b(TRAM, "drevo")
        rady = [.3] + [2.55] * (h > 3.6) + [4.95] * (h > 6.2) + [h - .12]
        for v in rady:
            s.obd(0, s.L, v - .08, v + .08, .022)
        m = max(2, int(round(s.L / 1.25)))
        for i in range(m + 1):
            u = np.clip(s.L * i / m, .09, s.L - .09)
            s.obd(u - .075, u + .075, .3, h - .1, .02)
        for a, b in zip(rady[:-1], rady[1:]):
            if b - a > 1.2 and s.L / m > .7:
                s.sikmo(.12, b - .1, s.L / m - .08, a + .1, .12, .021)
                s.sikmo(s.L - s.L / m + .08, a + .1, s.L - .12, b - .1, .12, .021)

    def sokl(self, s):
        self.G.b((138, 130, 118), "kamen")
        s.obd(0, s.L, 0, .95, .02)

    def valba(self, x, z, a, b, uhel, barva):
        R, e, n = obdelnik(x, z, a, b, uhel)
        c = np.array([x, z])
        g = self.zem(*R)
        y0, zak = float(g.min()) - .3, float(g.mean())
        hr = max(self.podel([c - e * max(a - b, .6) / 2, c + e * max(a - b, .6) / 2], q=90), 4.)
        he = float(np.clip(self.v([c + e * s * (a / 2 - .5) + n * t * (b / 2 - .5) for s in (-1, 0, 1) for t in (-1, 1)], 50), 2.4, hr - .5 * b / 2))
        self.S.prekazka(np.r_[R, R[:1]], -300., 900.)
        self.G.b(OMITKA[2], "omitka")
        K = R[::-1]                                          # po směru, ve kterém je vně vpravo
        P = c - e * max(a - b, .02) / 2, c + e * max(a - b, .02) / 2
        for i in range(4):
            s = Stena(self.G, K[i], K[(i + 1) % 4], y0)
            if np.dot(s.n, (K[i] + K[(i + 1) % 4]) / 2 - c) < 0:
                s = Stena(self.G, K[(i + 1) % 4], K[i], y0)
            self.G.b(OMITKA[2], "omitka")
            s.obd(0, s.L, 0, zak + he - y0)
            u, w = s.a + s.n * .3 - s.d * .3, s.a + s.d * (s.L + .3) + s.n * .3
            q = [P[int(np.argmin([np.hypot(*(o - t)) for o in P]))] for t in (u, w)]
            self.G.b(*STRECHA[barva])
            self.G.ctyr([u[0], zak + he, u[1]], [w[0], zak + he, w[1]], [q[1][0], zak + hr, q[1][1]], [q[0][0], zak + hr, q[0][1]])
            with self.S.zblizka():
                self.sokl(s)
                for k in range(max(1, int(s.L / 2.2))):
                    u = s.L * (k + .5) / max(1, int(s.L / 2.2))
                    for v in (1.3, 3.7):
                        if v + 1.2 < he:
                            s.okno(u, v, .75, 1.05)

    def plocha(self, x, z, a, b, uhel, barva):
        """Plechová nebo prkenná střecha na sloupcích; „A“ je skutečná přízemní stavba se zdmi."""
        R, e, n = obdelnik(x, z, a, b, uhel)
        g = float(self.zem(*R).mean())
        c = np.array([x, z])
        h = max(self.v([c + e * s * a * .35 + n * t * b * .35 for s in (-1, 0, 1) for t in (-1, 0, 1)], 60), 2.6)
        if barva == "A":
            self.S.prekazka(np.r_[R, R[:1]], -300., 900.)
            self.G.b((150, 148, 144), "beton").kvadr([x, g - .4, z], e, a, h + .4, b)
            self.G.b(*PLECH["A"]).kvadr([x, g + h, z], e, a + .16, .18, b + .16, True)
            return
        self.G.b(*PLECH[barva]).kvadr([x, g + h - .1, z], e, a, .1, b, True)
        self.G.b(LESENI, "drevo")
        for s in np.linspace(-1, 1, max(2, int(a / 2.6) + 1)):
            for t in np.linspace(-1, 1, max(2, int(b / 3) + 1)):
                p = c + e * s * (a / 2 - .15) + n * t * (b / 2 - .15)
                self.G.kvadr([p[0], g - .2, p[1]], e, .13, h + .12, .13)

    # --- zdi, věže, brána ---
    def delene(self, P, krok=2.):
        l = LineString(P)
        s = np.unique(np.r_[np.arange(0, l.length, krok), l.length, [l.project(Point(q)) for q in P]])
        s = s[np.r_[True, np.diff(s) > .15]]
        return shapely.get_coordinates(shapely.line_interpolate_point(l, s))

    def koruna(self, X, q=85):
        """Výška koruny zdi po úsecích, bez zubů: klouzavý medián měření."""
        h = np.array([self.v([p + [a, b] for a in (-.5, 0, .5) for b in (-.5, 0, .5)], q) for p in X])
        return np.array([np.median(h[max(0, i - 3):i + 4]) for i in range(len(h))])

    def hradba(self, P, tl):
        X = self.delene(P)
        g, h = self.zem(*X), np.maximum(self.koruna(X), 2.4) - .8
        self.S.zed(X, g - .5, g + h, tl, KAMEN, "kamen", rimsa=False)
        l = LineString(X)
        k = max(1, int(l.length / 2.1))
        for i in range(k):
            s = l.length * (i + .5) / k
            a, b = (np.array(l.interpolate(np.clip(s + t, 0, l.length)).coords[0]) for t in (-.5, .5))
            d = (b - a) / np.hypot(*(b - a))
            n = np.array([-d[1], d[0]])
            c = (a + b) / 2 + n * (tl / 2 - .18)
            y = float(np.interp(s, [l.project(Point(p)) for p in X], g + h))
            self.G.b(KAMEN, "kamen").kvadr([c[0], y - .02, c[1]], d, l.length / k + .02, .45, .36)
            self.G.kvadr([c[0], y + .4, c[1]], d, 1.15, .62, .36)

    def vez(self, x, z, r, druh, m=18):
        c = np.array([x, z])
        w = 2 * np.pi * np.arange(m + 1) / m
        K = c + r * np.c_[np.cos(w), -np.sin(w)]              # vně vpravo
        g = float(self.zem(*K).min())
        h = max(self.v([c + .75 * r * np.array([np.cos(a), np.sin(a)]) for a in w] + [c], 88), 2.4)
        self.S.prekazka(K, -300., 900.)
        top = g + (h - .9 if druh == "c" else h - 1.5 * r)
        self.G.b(KAMEN, "kamen")
        for a, b in zip(K[:-1], K[1:]):
            s = Stena(self.G, a, b, g - .5)
            s = s if np.dot(s.n, a - c) > 0 else Stena(self.G, b, a, g - .5)
            s.obd(0, s.L, 0, top - g + .5)
        if druh == "k":
            self.G.b((84, 90, 98), "drevo")
            R = c + (K - c) * (1 + .3 / r)
            for a, b in zip(R[:-1], R[1:]):
                a, b = (a, b) if krat(b - a, c - a) > 0 else (b, a)
                self.G.ctyr([b[0], top, b[1]], [a[0], top, a[1]], [x, top + 1.9 * r + .4, z], [x, top + 1.9 * r + .4, z])
                self.G.ctyr([a[0], top - .03, a[1]], [b[0], top - .03, b[1]], [x, top - .03, z], [x, top - .03, z])
            return
        self.G.b((150, 142, 126), "kamen")
        for a, b in zip(K[:-1], K[1:]):                      # podlaha ochozu
            a, b = (a, b) if krat(b - a, c - a) > 0 else (b, a)
            self.G.ctyr([b[0], top - .05, b[1]], [a[0], top - .05, a[1]], [x, top - .05, z], [x, top - .05, z])
        k = max(5, int(2 * np.pi * r / 1.7))
        for i in range(k):
            for a0, l, v in ((0, 1., .42), (.25, .5, .95)):
                a = 2 * np.pi * (i + a0 + l / 2) / k
                p = c + (r - .17) * np.array([np.cos(a), np.sin(a)])
                self.G.b(KAMEN, "kamen").kvadr([p[0], top - .05, p[1]], (-np.sin(a), np.cos(a)), 2 * np.pi * r / k * l + .03, v, .34)

    def ctvercova(self, x, z, a, uhel):
        R, e, n = obdelnik(x, z, a, a, uhel)
        g = float(self.zem(*R).min())
        h = max(self.v([[x, z] + e * s * a * .4 + n * t * a * .4 for s in (-1, 0, 1) for t in (-1, 0, 1)], 85), 3.) - .8
        self.S.prekazka(np.r_[R, R[:1]], -300., 900.)
        self.G.b(KAMEN, "kamen").kvadr([x, g - .5, z], e, a, h + .5, a)
        for i in range(4):
            u, w = (e, n) if i % 2 else (n, e)
            s = 1 if i < 2 else -1
            for k, (t, l, v) in enumerate([(0, a, .42)] + [(q * a / 3, .75, .98) for q in (-1.27, 0, 1.27)]):
                p = np.array([x, z]) + w * s * (a / 2 - .17) + u * t
                self.G.kvadr([p[0], g + h - .02, p[1]], u, l, v, .34)

    def prucelie(self, P, tl, leseni):
        X = self.delene(P)
        g, h = self.zem(*X), np.maximum(self.koruna(X, 90), 2.4)
        self.S.zed(X, g - .4, g + h, tl, (176, 166, 148), "kamen", rimsa=True)
        for a, b, ha, hb, ga in zip(X[:-1], X[1:], h[:-1], h[1:], g[:-1]):
            if np.hypot(*(b - a)) < 1.4 or not leseni:
                continue
            s = Stena(self.G, a, b, ga) if leseni > 0 else Stena(self.G, b, a, ga)       # okna na straně od lešení pryč
            s.a = s.a + s.n * tl / 2
            with self.S.zblizka():
                for v in np.arange(1.2, min(ha, hb) - 1.7, 3.1):
                    s.okno(s.L / 2, v, .8, 1.4, ram=(120, 108, 92))
        if leseni:
            self.leseni(P, -leseni, tl / 2 + .15)

    def leseni(self, P, strana, od, hl=1.9, vyska=None):
        """Trubkové lešení podél zdi: strana 1 = vpravo ve směru bodů."""
        X = self.delene(P, 2.4)
        d = np.gradient(X, axis=0)
        d /= np.maximum(np.hypot(*d.T)[:, None], 1e-6)
        n = np.c_[-d[:, 1], d[:, 0]] * strana
        g, h = self.zem(*X), np.maximum(self.koruna(X, 80), 2.6) if vyska is None else np.full(len(X), vyska)
        with self.S.zblizka():
            self.G.b(LESENI, "kov")
            for r in (od, od + hl):
                for p, m, ga, ha in zip(X, n, g, h):
                    q = p + m * r
                    self.G.trubka([[q[0], ga - .2, q[1]], [q[0], ga + ha * (1 if r == od else .82), q[1]]], .035, 4)
            for i in range(len(X)):
                for v in np.arange(2., h[i] * .82, 2.):
                    a, b = X[i] + n[i] * od, X[i] + n[i] * (od + hl)
                    self.G.trubka([[a[0], g[i] + v, a[1]], [b[0], g[i] + v, b[1]]], .03, 4)
                    if i + 1 < len(X):
                        c = X[i + 1] + n[i + 1] * (od + hl)
                        self.G.trubka([[b[0], g[i] + v, b[1]], [c[0], g[i + 1] + v, c[1]]], .03, 4)
                        if (i + int(v / 2)) % 2:
                            self.G.trubka([[b[0], g[i] + v - 2, b[1]], [c[0], g[i + 1] + v, c[1]]], .025, 4)

    def brana_a_mostky(self):
        x0, x1, z0, z1 = D.BRANA
        c, G = np.array([(x0 + x1) / 2, (z0 + z1) / 2]), self.G
        g = float(self.S.zem(*c))
        h = max(self.v([[x, z] for x in (x0 + 1, x1 - 1) for z in (z0 + .8, z1 - .8)], 80), 4.6)
        for x in (x0 + .4, x1 - .4):
            G.b(KAMEN, "kamen").kvadr([x, g - .4, c[1]], (1, 0), .8, h + .4, z1 - z0)
            self.S.prekazka(np.array([[x - .4, z0], [x + .4, z0], [x + .4, z1], [x - .4, z1], [x - .4, z0]]), -300., 900.)
        G.kvadr([c[0], g + 3.3, c[1]], (1, 0), x1 - x0 - 1.58, h - 3.3, z1 - z0, True)
        for s in (-1, 1):                                    # otevřená vrata
            G.b((94, 68, 46), "drevo").kvadr([c[0] + s * (x1 - x0 - 1.7) / 2, g, z0 - .6], (0, 1), 1.25, 3.2, .1)
        for M in D.MOSTKY:
            P = np.array(M)
            y = self.zem(*P).max() + .22
            Q = [[p[0], y, p[1]] for p in P]
            G.b((150, 128, 100), "drevo")
            G.ctyr(*(Q if krat(P[1] - P[0], P[2] - P[0]) < 0 else Q[::-1]))
            for a, b in ((P[0], P[3]), (P[1], P[2])):
                l = np.hypot(*(b - a))
                m = (a + b) / 2
                G.b(KAMEN, "kamen").kvadr([m[0], y - .6, m[1]], (b - a) / l, l, 1.45, .28)
        x, z = D.KASNA
        g = float(self.S.zem(x, z))
        w = np.linspace(0, 2 * np.pi, 13)
        K = np.c_[x + .75 * np.cos(w), z + .75 * np.sin(w)]
        self.S.zed(K, np.full(13, g - .2), np.full(13, g + .62), .2, KAMEN, "kamen", rimsa=False)

    # --- městská ulice ---
    def ulice(self, P, strana):
        l = LineString(P)
        k = max(1, int(round(l.length / 8.5)))
        lom = [l.project(Point(p)) for p in P[1:-1]]
        s = np.linspace(0, l.length, k + 1)
        s = np.array([next((q for q in lom if abs(q - a) < 3.2), a) for a in s])         # rozhraní domů patří do lomu ulice
        s = np.unique(np.r_[s, lom, 0, l.length])
        s = s[np.r_[True, np.diff(s) > 1.5]]
        for i, (a, b) in enumerate(zip(s[:-1], s[1:])):
            p, q = (np.array(l.interpolate(t).coords[0]) for t in (a, b))
            self.dum_ulice(*((p, q) if strana > 0 else (q, p)), i)
        self.leseni(P, -strana, 2.75, 1.7)

    def dum_ulice(self, a, b, i):
        G, r = self.G, self.r
        s = Stena(G, a, b, 0.)
        hl = 2.6
        g = float(self.zem(a, b).min())
        s.y0 = g - .3
        h = float(np.clip(self.podel([a - s.n * 1.2, b - s.n * 1.2], stranou=(-.6, 0, .6), q=75), 6.5, 14.)) - 1.3
        barva = MESTO[(i * 3 + r.integers(3)) % len(MESTO)]
        Q = np.array([a, b, b - s.n * hl, a - s.n * hl, a])
        self.S.prekazka(Q, -300., 900.)
        G.b(barva, "omitka")
        s.obd(0, s.L, 0, h + .3)
        for u, w in ((b, b - s.n * hl), (a - s.n * hl, a)):
            t = Stena(G, u, w, s.y0)
            G.b((168, 160, 148), "drevo")
            t.obd(0, t.L, 0, h + .3)
        z = Stena(G, b - s.n * hl, a - s.n * hl, s.y0)
        G.b((150, 126, 94), "drevo")
        z.obd(0, z.L, 0, h + 1.6)
        # mansarda s vikýři
        G.b((78, 80, 86), "kov")
        t0, t1 = h + .3, h + 1.6
        G.ctyr(s.bod(0, t0), s.bod(s.L, t0), s.bod(s.L, t1, -1.1), s.bod(0, t1, -1.1))
        G.ctyr(s.bod(0, t1, -1.1), s.bod(s.L, t1, -1.1), s.bod(s.L, t1, -hl), s.bod(0, t1, -hl))
        G.b(tuple(min(255, c + 16) for c in barva), "omitka")
        c = (a + b) / 2 + s.n * .12
        G.kvadr([c[0], s.y0 + t0 - .28, c[1]], s.d, s.L, .3, .5, True)
        G.kvadr([c[0], s.y0 + 3.9, c[1]], s.d, s.L, .16, .3, True)
        with self.S.zblizka():
            m = max(1, int(s.L / 2.35))
            pat = max(1, int((h - 4.2) / 3.05))
            dv = r.integers(m)
            for k in range(m):
                u = s.L * (k + .5) / m
                if k == dv:
                    s.dvere(u, 1.25, 2.6, (70, 48, 36))
                else:                                        # výkladce a okna přízemí
                    s.okno(u, .9, min(1.6, s.L / m - .6), 2.1, ram=(64, 52, 44), sklo=(44, 50, 56))
                for f in range(pat):
                    v = 4.65 + 3.05 * f
                    if v + 1.75 < h:
                        G.b(tuple(min(255, c_ + 22) for c_ in barva), "omitka")
                        s.obd(u - .72, u + .72, v - .16, v + 1.95, .02)
                        s.okno(u, v, 1., 1.7, ram=(226, 222, 212), sklo=(46, 54, 62))
                if k % 2 == 0 and s.L > 4:
                    p = s.a + s.d * u - s.n * .55
                    G.b((210, 204, 192), "beton").kvadr([p[0], s.y0 + t0 + .1, p[1]], s.d, 1., 1.15, .9)
                    s.okno(u, t0 + .2, .6, .8, ram=(226, 222, 212))

    def vse(self):
        n0 = sum(c[5] for c in self.G.c.values())
        for d in domy():
            self.dum(*d)
        for v in D.VALBY:
            self.valba(*v)
        for p in D.PLOCHE:
            self.plocha(*p)
        for h in D.HRADBY:
            self.hradba(*h)
        for p in D.PRUCELI:
            self.prucelie(*p)
        for P, tl in D.NIZKE:
            self.prucelie(P, tl, 0)
        for v in D.VEZE:
            self.vez(*v)
        for v in D.CTVERCOVE:
            self.ctvercova(*v)
        self.brana_a_mostky()
        for u in D.ULICE:
            self.ulice(*u)
        print("filmové kulisy: domků", len(domy()), "věží", len(D.VEZE) + len(D.CTVERCOVE), "vrcholů", sum(c[5] for c in self.G.c.values()) - n0)


if __name__ == "__main__":
    sys.exit("volá stavby.py")
