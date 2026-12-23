"""Drobné stavby z mapy, kolem kterých se chodí: kříže, boží muka, kaplička, pomníky, plastiky, hodiny, vlajkové stožáry a vedení 22 kV.

Polohy z OSM srovnané podle snímku 5 cm. Plastiky jsou autorská díla: stojí tu jen podstavec ve skutečné velikosti a na něm vlastní prostý tvar,
podoba soch se nekopíruje. Pomníky a kříže jsou obecné tvary bez nápisů.
"""
import sys

import numpy as np
import shapely
from scipy.spatial import ConvexHull
from shapely.geometry import Point

from spolecne import vystup

KAMEN, PISKOVEC, TMAVY, OCEL, BILA = (150, 146, 138), (188, 172, 142), (52, 53, 55), (178, 182, 186), (226, 225, 220)
KRIZE = ((-1494.6, 386.9, 4.2, .5), (-1769.2, 3.8, 3.9, -.6))
MUKA = ((-1033, -291, 2.7), (-1100, -298, 2.7), (1224, 648, 2.9))
POMNIKY = ((-321.6, -248.2, 1.7, 1.28, (4., 1.6)), (-1584.4, 310.2, 1.8, .8, None), (-1106, -480, 1.6, 1.1, None), (-346, 642, 1.9, .2, None))
HODINY = ((-1517.2, 401.2, 4.6), (-9., -130.2, 4.4))
VLAJKY = ((222.4, 287.2), (221., 289.8), (219.2, 292.4))
# plastiky: střed, půdorys podstavce, výška podstavce, natočení, tvar, výška tvaru
PLASTIKY = ((-45.3, -35.6, 1.3, 1.3, .25, .5, "jehla", 5.4), (-639.6, 490.6, 2.6, 2.6, .35, .1, "hranoly", 2.6), (38., -250., .95, 1.9, .2, .1, "hranoly", 1.7),
            (92.8, -393.2, 1.2, 1.2, .3, .3, "koule", 1.2), (-1103.8, 343., 4.2, 4.2, .06, .79, "koule", 1.5), (-216.6, 61.4, 1.6, 1.2, .3, .4, "hranoly", 1.6),
            (-205.8, 54.6, .6, 1.8, .1, .25, "hranoly", 1.1), (1017, 344, 1.1, .9, .1, .7, "hranoly", 1.3))


class Pamatky:
    def __init__(self, S):
        self.S, self.G = S, S.G

    def stoji(self, x, z, r=.5):
        self.S.prekazka(shapely.get_coordinates(Point(x, z).buffer(r, quad_segs=1)), -300., 900.)
        return float(self.S.zem(x, z))

    def krize(self):
        for x, z, v, u in KRIZE:
            g, e = self.stoji(x, z, .6), np.array([np.cos(u), np.sin(u)])
            self.G.b(PISKOVEC, "beton")
            for h, y, s in ((.35, -.1, 1.35), (.9, .25, .82), (.18, 1.15, .95)):
                self.G.kvadr([x, g + y, z], e, s, h, s)
            self.G.kvadr([x, g + 1.33, z], e, .2, v - 1.33, .17)
            self.G.kvadr([x, g + v - .95, z], e, 1.15, .2, .16, True)

    def muka(self):
        for x, z, v in MUKA:
            g, e = self.stoji(x, z, .4), np.array([1., 0.])
            self.G.b(PISKOVEC, "beton").kvadr([x, g - .1, z], e, .8, .35, .8)
            self.G.kvadr([x, g + .25, z], e, .34, v - 1.15, .34)
            self.G.kvadr([x, g + v - .9, z], e, .58, .62, .5, True)
            self.G.b((120, 76, 58), "beton").kvadr([x, g + v - .28, z], e, .74, .1, .66, True)
            self.G.kvadr([x, g + v - .18, z], e, .44, .16, .4)

    def kaplicka(self, x=-1974.6, z=594.1, u=.12):
        """Výklenková kaplička v Holyni: omítnutý kvádr, výklenek a sedlová stříška z tašek."""
        g, e = self.stoji(x, z, .9), np.array([np.cos(u), np.sin(u)])
        n = np.array([-e[1], e[0]])
        self.G.b((232, 226, 208), "beton").kvadr([x, g - .2, z], e, 1.5, 2.3, 1.25)
        c = np.array([x, z]) + n * .64
        self.G.b((74, 70, 64), "hladka").kvadr([c[0], g + .85, c[1]], e, .62, .95, .02)
        self.G.b((176, 92, 60), "beton")
        a, b = np.array([x, z]) - e * .9, np.array([x, z]) + e * .9
        for s in (1, -1):
            p, q = a + n * s * .8, b + n * s * .8
            P = [[p[0], g + 2.02, p[1]], [q[0], g + 2.02, q[1]], [b[0], g + 2.72, b[1]], [a[0], g + 2.72, a[1]]]
            self.G.ctyr(*(P if s > 0 else P[::-1]))
        self.G.b((232, 226, 208), "beton")
        for t, s in ((a, -1), (b, 1)):
            t = t - e * .12 * s
            P = [[t[0] + n[0] * .62, g + 2.08, t[1] + n[1] * .62], [t[0], g + 2.64, t[1]], [t[0] - n[0] * .62, g + 2.08, t[1] - n[1] * .62]]
            P = P if s < 0 else P[::-1]
            self.G.ctyr(P[0], P[1], P[2], P[2])

    def pomniky(self):
        for x, z, v, u, deska in POMNIKY:
            e = np.array([np.cos(u), np.sin(u)])
            g = self.stoji(x, z, .5)
            if deska:
                c = np.array([x, z]) - e * deska[0] / 2
                self.G.b((168, 164, 156), "beton").kvadr([c[0], g - .1, c[1]], e, deska[0], .14, deska[1])
            self.G.b(KAMEN, "beton").kvadr([x, g - .1, z], e, .35 if deska else .9, .3, 1.1 if deska else .6)
            self.G.kvadr([x, g + .2, z], e, .22 if deska else .7, v - .2, .8 if deska else .28)

    def hodiny(self):
        """Hodiny na sloupu: čtyři ciferníky."""
        for x, z, v in HODINY:
            g = self.stoji(x, z, .2)
            self.G.b((44, 48, 52), "kov").trubka([[x, g - .2, z], [x, g + v - .7, z]], .075, 10)
            self.G.kvadr([x, g + v - .75, z], np.array([1., 0.]), .78, .8, .78, True)
            for k in range(4):
                a = k * np.pi / 2
                n, e = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
                c = np.array([x, z]) + n * .4
                self.G.b((236, 236, 230), "hladka").kvadr([c[0], g + v - .68, c[1]], e, .64, .64, .02)
                self.G.b((24, 24, 26), "hladka")
                for w, l in ((.9, .17), (2.4, .26)):     # ručičky: čas v modelu běží, takže jen naznačené
                    p = np.array([c[0] + n[0] * .014, g + v - .36, c[1] + n[1] * .014])
                    d = np.array([e[0] * np.sin(w), np.cos(w), e[1] * np.sin(w)]) * l
                    with self.S.zblizka():
                        self.G.trubka([p, p + d], .012, 4)

    def portiky(self):
        """Dva vjezdové portiky na průčelí hlavní budovy ateliérů: deska 16 × 5,2 m na pěti pilířích (rozměry z kolmého pohledu do fotogrammetrie)."""
        G, a = self.G, np.radians(52)
        ex, n, c = np.array([-np.cos(a), -np.sin(a)]), np.array([np.sin(a), -np.cos(a)]), np.array([808., 238.])
        for u0, u1 in ((-35.5, -19.5), (18.5, 34.5)):
            r = [c + ex * u + n * d for u, d in ((u0, -.2), (u1, -.2), (u1, 5.2), (u0, 5.2))]
            G.b((150, 136, 116), "beton").deska(shapely.geometry.Polygon(r), 26.6, .5)
            G.b((112, 78, 58), "beton").deska(shapely.geometry.Polygon(r).buffer(.12, join_style="mitre"), 26.72, .16)
            for u in np.linspace(u0 + .55, u1 - .55, 5):
                x, z = c + ex * u + n * 4.6
                y = float(self.S.zem(x, z)) - .3
                G.b((146, 132, 112), "kamen").kvadr((x, y, z), ex, .85, 26.12 - y, .75)
                self.S.prekazka([c + ex * (u + p) + n * (4.6 + q) for p, q in ((-.42, -.37), (.42, -.37), (.42, .37), (-.42, .37))], -300., 900.)

    def vlajky(self):
        for i, (x, z) in enumerate(VLAJKY):
            g = self.stoji(x, z, .15)
            self.G.b((214, 216, 218), "kov").trubka([[x, g - .3, z], [x, g + 4.5, z], [x, g + 9., z]], .05, 8)
            c = ((222, 222, 218), (196, 60, 52), (60, 92, 150))[i]
            t = np.linspace(0, 1.05, 7)
            q = np.stack([x + t * .8, np.zeros(7), z + t * .5 + .07 * np.sin(t * 7)], -1)
            self.G.b(c, "hladka")
            for a, b in zip(q[:-1], q[1:]):
                P = [a + [0, g + 6.1, 0], b + [0, g + 6.1, 0], b + [0, g + 8.8, 0], a + [0, g + 8.8, 0]]
                self.G.ctyr(*P)
                self.G.ctyr(*P[::-1])

    def plastiky(self):
        for x, z, a, b, hp, u, tvar, v in PLASTIKY:
            e = np.array([np.cos(u), np.sin(u)])
            n = np.array([-e[1], e[0]])
            g = float(self.S.zem(x, z))
            r = np.array([[x, z]] * 5) + np.array([[a, b], [a, -b], [-a, -b], [-a, b], [a, b]]) @ np.stack([e, n]) / 2
            if hp > .15:
                self.S.prekazka(r, -300., 900.)
            self.G.b(TMAVY if tvar == "koule" else KAMEN, "beton").kvadr([x, g - .2, z], e, a, hp + .2, b)
            y = g + hp
            if tvar == "jehla":                          # čtyřboký jehlanec
                self.G.b(KAMEN, "beton")
                for k in range(6):
                    s = .62 - .07 * k
                    self.G.kvadr([x, y + v * k / 6, z], e, s, v / 6 + .01, s)
            elif tvar == "koule":
                self.G.b(OCEL, "kov")
                f = np.linspace(-np.pi / 2, np.pi / 2, 9)
                R = v / 2
                for f0, f1 in zip(f[:-1], f[1:]):
                    q = np.linspace(0, 2 * np.pi, 17)
                    P = lambda f_, w: [x + R * np.cos(f_) * np.cos(w), y + R + R * np.sin(f_), z + R * np.cos(f_) * np.sin(w)]
                    for w0, w1 in zip(q[:-1], q[1:]):
                        self.G.ctyr(P(f0, w1), P(f0, w0), P(f1, w0), P(f1, w1))
                self.stoji(x, z, R * .7)
            else:
                self.G.b((142, 138, 130), "beton")
                for k, (s, h) in enumerate(((.52, .45), (.4, .33), (.26, .22))):
                    d = np.array([np.cos(u + .5 * k), np.sin(u + .5 * k)])
                    self.G.kvadr([x, y + v * (.45 if k == 1 else .78 if k == 2 else 0), z], d, min(a, b) * s * 1.2, v * h + .02, min(a, b) * s)

    def vedeni(self):
        """Venkovní vedení 22 kV na západním okraji: betonové sloupy s konzolou a tři prověšené vodiče."""
        sys.path.insert(0, "/home/claude/barrandov/gen")
        import geo
        N, W, _ = geo.osm()
        n = 0
        stoji = set()
        for i, (u, t) in W.items():
            if t.get("power") != "line":
                continue
            q = geo.pts(N, W[i])[:, :2] * (1, -1)
            q = q[(q[:, 0] > -2046) & (q[:, 0] < 1240) & (np.abs(q[:, 1]) < 1270)]
            if len(q) < 2:
                continue
            P = []
            for k, (x, z) in enumerate(q):
                d = q[min(k + 1, len(q) - 1)] - q[max(k - 1, 0)]
                e = np.array([-d[1], d[0]]) / max(np.hypot(*d), 1e-6)
                g = float(self.S.zem(x, z))
                if (round(x), round(z)) not in stoji:
                    stoji.add((round(x), round(z)))
                    self.stoji(x, z, .25)
                    self.G.b((172, 168, 160), "beton").trubka([[x, g - .4, z], [x, g + 5.4, z]], .19, 10)
                    self.G.trubka([[x, g + 5.4, z], [x, g + 11.2, z]], .15, 10)
                    self.G.b((96, 100, 102), "kov").kvadr([x, g + 10.4, z], e, 2.3, .12, .12, True)
                    n += 1
                P.append([(np.array([x, z]) + e * s, g + (10.7 if s else 11.5)) for s in (-1.05, 0, 1.05)])
            self.G.b((58, 58, 60), "drat")
            for A, B in zip(P[:-1], P[1:]):
                for (a, ya), (b, yb) in zip(A, B):
                    l = float(np.hypot(*(b - a)))
                    s = np.linspace(0, 1, max(3, int(l / 8)))
                    self.G.trubka(np.c_[a[0] + (b[0] - a[0]) * s, ya + (yb - ya) * s - 4 * s * (1 - s) * l * .017, a[1] + (b[1] - a[1]) * s], .02, 4)
        return n

    def skalky(self):
        """Balvany kolem jezírek ve vnitroblocích: mlat, ve kterém leží malá nádrž, je skalka."""
        P = vystup("plochy.pkl")
        nadrze = [q for _, c, q in P if c == 500 and q.area < 60]
        rng, n = np.random.default_rng(11), 0
        for Q in (q for _, c, q in P if c == 798):
            J = [q for q in nadrze if q.distance(Q) < .1]
            if not J:
                continue
            voda, uvnitr = shapely.union_all(J), Q.buffer(-.7)
            x0, z0, x1, z1 = Q.bounds
            K = [np.array(b.interpolate(t).coords[0]) for q in J for b in [q.buffer(.28).exterior] for t in np.arange(0, b.length, .62)]
            K = [(p, rng.uniform(.4, .95)) for p in K]
            V = rng.uniform((x0, z0), (x1, z1), (int(Q.area * 2.2), 2))
            d = shapely.distance(voda, shapely.points(V))
            K += [(p, rng.uniform(.25, .6) if u > 2 else rng.uniform(.35, .8)) for p, u in zip(V, d) if .6 < u and rng.random() < (.42 if u < 2 else .16)]
            for p, r in K:
                if not uvnitr.contains(Point(p)) or voda.contains(Point(p)):
                    continue
                self.balvan(rng, p, r)
                n += 1
        return n

    def balvan(self, rng, p, r):
        """Zploštělý hranatý kámen se seříznutým vrškem, zapuštěný do země."""
        a = rng.normal(size=(13, 3))
        a *= (np.array([.5, .34, .5]) * r * rng.uniform(.75, 1.2, 3)) / np.linalg.norm(a, axis=1)[:, None]
        a[:, 1] = np.minimum(a[:, 1], .24 * r)
        g = float(self.S.zem(*p)) + .06 * r
        t = rng.uniform(.86, 1.06)
        self.G.b(tuple(int(c * t) for c in (196, 182, 152)), "beton")
        a += [p[0], g, p[1]]
        s = a.mean(0)
        for f in ConvexHull(a).simplices:
            A, B, C = a[f]
            if np.dot(np.cross(B - A, C - A), A - s) < 0:
                B, C = C, B
            self.G.ctyr(A, B, C, C)

    def vse(self):
        self.portiky()
        for f in (self.krize, self.muka, self.kaplicka, self.pomniky, self.hodiny, self.vlajky, self.plastiky):
            f()
        print("drobné památky: křížů a muk", len(KRIZE) + len(MUKA), "pomníků", len(POMNIKY), "plastik", len(PLASTIKY), "sloupů vedení 22 kV", self.vedeni(), "balvanů", self.skalky())
