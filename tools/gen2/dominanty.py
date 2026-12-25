"""Stavby, podle kterých se na Barrandově orientuje oko a které 3D model města nemá: komíny kotelen, stožáry, zvonička a tobogány.

Kotelny sídliště mají čtyři betonové roury vedle sebe (průměr 2 m, průduch 0,9 m, nahoře prstenec; skruže a hnědý vršek podle uliční fotky). Poloha je z mapy (OSM, KODA 3369 až 3374,
1076), střed a výška z měření povrchu (s výškou v mapě souhlasí na metr), natočení čtveřice ze snímku 5 cm. Výška stožárů je z délky stínu.
Tobogány AquaDreamu: osa z mapy, výška po délce z měření povrchu.
"""
import sys

import numpy as np
import shapely
from shapely.geometry import Point

BETON, OCEL, REZ = (208, 204, 195), (186, 190, 194), (116, 74, 54)
# čtveřice rour: střed podle mapy, natočení úhlopříčky ve stupních
CTVERICE = ((-90, -157, 63), (-294, -474, 61), (105, 133, 15), (-230, 259, 17), (-601, 439, 36), (456.5, -358, 14), (232, -413, 18))
# stožáry: střed, výška, příhradový
STOZARY = ((-1500, 850, 38., False), (-1307, 855.5, 41.5, False), (72.3, 427, 36., True), (1014.2, -677.5, 25., False))
SOLARY = ((165613, 21.2, 3.15),)                          # dům, směr řad (stupně od osy x k z), rozteč řad
PRUH = {"tobogan": [926207518, 926207519, 926207520], "bily": [926207521, 926207522]}
# výška osy roury nad terénem po délce dráhy
VYSKA = {"tobogan": ([0, 30, 43, 49, 59, 68, 76, 88, 95], [11., 8.6, 6.7, 5.2, 4.2, 3.5, 3.2, 2.3, 1.9]),
         "bily": ([0, 7, 12, 23, 26, 31, 36, 43, 54], [7.4, 5.4, 4.9, 4.4, 3.6, 3.1, 2.5, 2.1, 1.7])}
BARVA = {"tobogan": (206, 150, 134), "bily": (206, 202, 194)}
PRELIV = (-1853.2, -1229.4, 4.45, -20.5)                 # střed, poloměr a výška koruny šachtového přelivu
SLOUPY = ((-719.4, 731.), (-719.6, 743.4), (-710., 749.4), (-700.8, 749.2), (-688., 745.6))     # podpěry s rameny uprostřed smyček


def bez_komina(q):
    """Trojúhelníky kotelny (E, N, výška) bez krabice, kterou má 3D model města místo komína."""
    v = q[..., 2]
    nej = v.max()
    niz = v[v < nej - 8]
    if not len(niz) or ((v > niz.max() + 1) & (v < nej - 1.5)).any():      # mezi střechou a vrškem jsou další patra: obyčejný vysoký dům
        return q
    q = q[v.max(1) < niz.max() + 1]
    return q if len(q) and np.ptp(q[..., 2]) > 1 else q[:0]


class Dominanty:
    def __init__(self, S):
        self.S, self.G = S, S.G

    def roura(self, x, z, y0, y1, r, barva, druh="beton", n=18, pruduch=0.):
        """Svislá roura; s průduchem má nahoře prstenec a tmavý otvor."""
        G = self.G
        G.b(barva, druh).trubka([[x, y0, z], [x, (y0 + y1) / 2, z], [x, y1, z]], r, n)
        if pruduch:
            G.b(barva, druh).trubka([[x, y1 - .45, z], [x, y1 + .02, z]], r + .07, n)
            G.deska(Point(x, z).buffer(r + .07, quad_segs=5).difference(Point(x, z).buffer(pruduch, quad_segs=4)), y1 + .02)
            G.b((34, 32, 31), "beton").deska(Point(x, z).buffer(pruduch + .02, quad_segs=4), y1 - .28)
        else:
            G.deska(Point(x, z).buffer(r, quad_segs=4), y1)

    def skruze(self, x, z, y0, y1, k):
        """Komín z betonových skruží po 1,15 m: každá trochu jiná, mezi nimi tmavá spára, nahoře pět skruží hnědě natřených."""
        G, r = self.G, np.random.RandomState(int(abs(x) * 7 + abs(z) * 3) + k)
        n = int(round((y1 - y0) / 1.15))
        h = (y1 - y0) / n
        for i in range(n):
            b = np.array((98, 58, 52) if i >= n - 5 else (168, 157, 140)) * r.uniform(.92, 1.07)
            a = y0 + h * i
            G.b(tuple(int(v) for v in b), "beton").trubka([[x, a + .035, z], [x, a + h / 2, z], [x, a + h - .005, z]], .97 + r.uniform(-.008, .008), 16)
            G.b(tuple(int(v * .42) for v in b), "hladka").trubka([[x, a - .01, z], [x, a + .04, z]], .945, 16)
        self.roura(x, z, y1 - .5, y1, .955, (110, 72, 64), "beton", 18, .45)

    def ctverice(self, x, z, uhel, H, T):
        from hmoty import K
        from spolecne import X0, Z0
        i, j = int((x - X0) / K), int((z - Z0) / K)
        w = (H - T)[j - 8:j + 9, i - 8:i + 9]
        v = float(w.max())
        q = np.argwhere(w > v - 3.)
        c = np.unravel_index(int(w.argmax()), w.shape)
        q = q[np.hypot(*(q - c).T) < 6]                  # jen bezprostřední okolí vršku, ne střecha vedlejšího domu
        cx, cz = X0 + (i - 8 + q[:, 1].mean() + .5) * K, Z0 + (j - 8 + q[:, 0].mean() + .5) * K
        g = float(self.S.zem(cx, cz))
        for k in range(4):
            a = np.radians(uhel + 90 * k)
            px, pz = cx + 1.36 * np.cos(a), cz + 1.36 * np.sin(a)
            self.skruze(px, pz, g - .8, g + v - (.35 if k % 2 else 0), k)
        self.S.prekazka(shapely.get_coordinates(Point(cx, cz).buffer(2.3, quad_segs=3)), -300., 900.)
        return v

    def pata(self, x, z):
        self.S.prekazka(shapely.get_coordinates(Point(x, z).buffer(.8, quad_segs=2)), -300., 900.)

    def stozar(self, x, z, v, prihradovy):
        """Stožár operátora: kónická ocelová roura, nebo příhradový čtyřboký jehlan; nahoře tři skupiny antén."""
        G, g = self.G, float(self.S.zem(x, z))
        if prihradovy:
            G.b(OCEL, "kov")
            n = 9
            s = lambda h: 1.75 - 1.15 * h / v            # polovina strany
            ro = ((1, 1), (1, -1), (-1, -1), (-1, 1))
            for a, b in ro:
                G.trubka([[x + a * s(0), g - .3, z + b * s(0)], [x + a * s(v), g + v, z + b * s(v)]], .075, 6)
            with self.S.zblizka(False):
                for k in range(n):
                    h0, h1 = v * k / n, v * (k + 1) / n
                    for (a, b), (c, d) in zip(ro, ro[1:] + ro[:1]):
                        G.trubka([[x + a * s(h0), g + h0, z + b * s(h0)], [x + c * s(h1), g + h1, z + d * s(h1)]], .04, 4)
                        G.trubka([[x + a * s(h1), g + h1, z + b * s(h1)], [x + c * s(h1), g + h1, z + d * s(h1)]], .035, 4)
            r = .7
        else:
            for k in range(4):                           # kužel po čtyřech dílech
                h0, h1 = v * k / 4, v * (k + 1) / 4
                G.b(OCEL, "kov").trubka([[x, g + h0 - (.4 if k == 0 else 0), z], [x, g + h1, z]], .62 - .11 * k, 14)
            r = .35
        for y in (v - 1.4, v - 4.6):
            G.b(OCEL, "kov").trubka([[x + (r + .55) * np.cos(a), g + y, z + (r + .55) * np.sin(a)] for a in np.linspace(0, 2 * np.pi, 13)], .05, 5)
            for k in range(6):
                a = k * np.pi / 3 + .3
                c = np.array([x + (r + .72) * np.cos(a), z + (r + .72) * np.sin(a)])
                G.b((222, 223, 222), "hladka").kvadr([c[0], g + y - 1., c[1]], np.array([-np.sin(a), np.cos(a)]), .3, 2., .16, True)
        G.b((174, 178, 178), "kov").kvadr([x + 2.6, g, z - 1.6], np.array([.86, .5]), 2.1, 2.1, 1.3)          # skříň s technikou
        self.pata(x, z)

    def zvonicka(self, x=-1015.3, z=344., v=7.8, s=.95, uhel=.62):
        """Zvonička v Schránilově ulici: čtyři sloupy, rozpěry, kříže v patě a zvon."""
        G, g = self.G, float(self.S.zem(x, z))
        u, w = np.array([np.cos(uhel), np.sin(uhel)]) * s, np.array([-np.sin(uhel), np.cos(uhel)]) * s
        R = [np.array([x, z]) + a * u + b * w for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        G.b(REZ, "kov")
        for p in R:
            G.kvadr([p[0], g - .3, p[1]], u / s, .16, v + .3, .16)
        for a, b in zip(R, R[1:] + R[:1]):
            m, e = (a + b) / 2, (b - a) / np.hypot(*(b - a))
            for y in (2.3, 5.2, v - .16):
                G.kvadr([m[0], g + y, m[1]], e, 2 * s, .14, .1, True)
            for p, q in ((a, b), (b, a)):
                G.trubka([[p[0], g + .1, p[1]], [q[0], g + 2.3, q[1]]], .035, 5)
        G.kvadr([x, g + v - .02, z], u / s, 2.5, .1, 2.5, True)
        G.b((128, 98, 52), "kov")                        # zvon
        for y0, y1, r in ((5.45, 5.6, .46), (5.6, 5.95, .36), (5.95, 6.25, .27)):
            G.trubka([[x, g + y0, z], [x, g + y1, z]], r, 14)
        G.trubka([[x, g + 6.2, z], [x, g + v - .1, z]], .05, 5)
        for p in R:
            self.S.prekazka(shapely.get_coordinates(Point(p).buffer(.16, quad_segs=1)), -300., 900.)

    def tobogany(self):
        """Dva krytý tobogány AquaDreamu s podpěrami uprostřed smyček."""
        sys.path.insert(0, "/home/claude/barrandov/gen")
        import geo
        N, W, _ = geo.osm()
        osy = []
        for jm, ids in PRUH.items():
            q = np.concatenate([geo.pts(N, W[i])[:, :2] for i in ids if i in W]) * (1, -1)
            q = q[np.r_[True, np.hypot(*np.diff(q, axis=0).T) > .05]]
            l = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
            t = np.linspace(0, l[-1], int(l[-1] / .55))
            c = np.stack([np.interp(t, l, q[:, k]) for k in (0, 1)], -1)
            k = np.array([1, 2, 3, 2, 1]) / 9.           # zaoblit lomy mapy
            c[2:-2] = np.stack([np.convolve(c[:, j], k, "valid") for j in (0, 1)], -1)
            g = float(np.median(self.S.zem(c[:, 0], c[:, 1])))
            y = g + np.interp(t, *VYSKA[jm])
            self.G.b(BARVA[jm], "hladka").trubka(np.c_[c[:, 0], y, c[:, 1]], .56, 14)
            with self.S.zblizka():                       # příruby dílů
                self.G.b(tuple(int(v * .86) for v in BARVA[jm]), "hladka")
                for i in range(4, len(t) - 2, 5):
                    d = np.array([c[i + 1, 0] - c[i, 0], y[i + 1] - y[i], c[i + 1, 1] - c[i, 1]])
                    d = d / np.linalg.norm(d) * .05
                    p = np.array([c[i, 0], y[i], c[i, 1]])
                    self.G.trubka([p - d, p + d], .62, 14)
            osy.append(np.c_[c[:, 0], y, c[:, 1]])
        P = np.concatenate(osy)
        for x, z in SLOUPY:
            g = float(self.S.zem(x, z))
            d = np.hypot(P[:, 0] - x, P[:, 2] - z)
            b = P[(d < 5.5) & (d > 1.2)]
            if not len(b):
                continue
            self.G.b(OCEL, "kov").trubka([[x, g - .3, z], [x, float(b[:, 1].max()) + .5, z]], .17, 10)
            a = np.arctan2(b[:, 2] - z, b[:, 0] - x)
            for w in np.arange(-np.pi, np.pi, np.pi / 3):
                i = np.flatnonzero(np.abs((a - w + np.pi) % (2 * np.pi) - np.pi) < .12)
                for y_ in {round(float(v) * 1.2) for v in b[i, 1]}:       # rameno ke každé rouře nad sebou
                    j = i[int(np.argmin(np.abs(b[i, 1] * 1.2 - y_)))]
                    self.G.trubka([[x, b[j, 1] - .5, z], [b[j, 0], b[j, 1] - .5, b[j, 2]]], .07, 6)
            self.pata(x, z)

    def ostatni(self):
        """Komíny jiného tvaru: ocelová dvojice u továrny, čtyři nerezové roury na štítu, hranaté šachty."""
        z_ = self.S.zem
        g = float(z_(656, 78))
        self.roura(656., 78., g - .5, g + 28., .85, OCEL, "kov", 16, .34)
        self.roura(654.7, 76.9, g - .5, g + 27., .22, OCEL, "kov", 10)
        self.G.b(OCEL, "kov").trubka([[656., g + 4.6, 78.], [659., g + 4.6, 79.6], [662.4, g + 4.6, 82.2]], .34, 10)
        self.pata(656, 78)
        for k in range(4):
            x, z = 541.6 - .33 * k, -51.6 + 1.3 * k
            self.roura(x, z, float(z_(x, z)) - .3, float(z_(x, z)) + 15.6, .36, OCEL, "kov", 12, .24)
        for x, z, u, a, b, v, c in ((774., -176., -1.01, 3.5, 2.2, 23.3, (172, 158, 140)), (594.8, -443.2, 1.48, 3.7, 1.35, 12.9, (222, 222, 217))):
            g, e = float(z_(x, z)), np.array([np.cos(u), np.sin(u)])
            self.G.b(c, "beton").kvadr([x, g - .5, z], e, a, v + .5, b)
            self.G.b((60, 58, 56), "beton")
            for i in range(3):
                p = np.array([x, z]) + e * (i - 1) * a * .29
                self.roura(p[0], p[1], g + v - .2, g + v + .45, .28, OCEL, "kov", 10, .2)

    def preliv(self):
        """Šachtový přeliv retenční nádrže v Dalejském údolí: betonový válec s nálevkou a šachtou, zapuštěný do hráze (kružnice z technické mapy, výška z měření terénu)."""
        G, (x, z, r, y) = self.G, PRELIV
        w = np.linspace(0, 2 * np.pi, 41)
        kruh = lambda q, h: np.c_[x + q * np.cos(w), np.broadcast_to(h, w.shape), z + q * np.sin(w)]
        dole = np.array([float(self.S.zem(*p)) - .6 for p in kruh(r + .3, 0.)[:, [0, 2]]])
        for (q0, h0), (q1, h1), barva in (((r, dole), (r, y - .12), BETON), ((r, y - .12), (r - .12, y), BETON), ((r - .12, y), (3.35, y), (214, 210, 201)), ((3.35, y), (2.34, y - .55), (188, 184, 174)),
                                          ((2.34, y - .55), (1.48, y - 1.9), (160, 156, 147)), ((1.48, y - 1.9), (1.48, y - 6.5), (92, 90, 85))):
            a, b = kruh(q0, h0), kruh(q1, h1)
            G.b(barva, "beton").ctyrky(a[:-1], a[1:], b[1:], b[:-1])
        G.b((40, 42, 44), "hladka").deska(Point(x, z).buffer(1.5), y - 6.4, .1)
        self.S.prekazka(kruh(r + .05, 0.)[:, [0, 2]], dole - 1, np.full(len(w), y + 1.1))
        with self.S.zblizka():
            self.S.zabradli_trubky(kruh(r - .25, 0.)[:, [0, 2]], 1.1, (150, 156, 160), 2.2, 2, y=lambda x, z: np.full(np.shape(x), y))

    def solary(self):
        """Řady solárních panelů na střechách obchodního domu: rozteč a směr řad ze snímku 5 cm, sklon 14 stupňů k jihu."""
        from spolecne import vystup
        G, n = self.G, 0
        for dum, uhel, roztec in SOLARY:
            e, f = (np.array([np.cos(np.radians(uhel + d)), np.sin(np.radians(uhel + d))]) for d in (0, 90))
            for p, y, b, _ in vystup("budovy.pkl")["strechy"]:
                c = p.centroid
                if b != dum or p.area < 150 or y < float(self.S.zem(c.x, c.y)) + 3:
                    continue
                vn, r = p.buffer(-1.5, join_style="mitre"), np.random.RandomState(int(p.area))
                k = shapely.get_coordinates(vn) @ f
                for v in np.arange(k.min() + .9, k.max() - 1.2, roztec):
                    for q in shapely.get_parts(shapely.intersection(vn, shapely.LineString([f * v - e * 500, f * v + e * 500]))):
                        t = np.sort(shapely.get_coordinates(q) @ e)
                        if len(t) < 2 or t[1] - t[0] < 4:
                            continue
                        do = t[1] - r.choice([0., 0., 3.2, 6.4]) if t[1] - t[0] > 14 else t[1]      # u výlezu a vzduchotechniky je řada kratší
                        for u in np.arange(t[0] + .3, do - 1.1, 1.06):
                            A, B = e * u + f * (v + 1.6), e * (u + 1.02) + f * (v + 1.6)
                            C, D = e * (u + 1.02) + f * v, e * u + f * v
                            bod = lambda w, h: (w[0], y - .42 + h, w[1])
                            G.b((30, 36, 52), "kov").ctyr(bod(A, .22), bod(B, .22), bod(C, .62), bod(D, .62))
                            G.b((126, 128, 130), "kov").ctyr(bod(C, 0), bod(D, 0), bod(D, .62), bod(C, .62))
                            n += 1
        return n

    def vse(self):
        from hmoty import povrch
        H, T = povrch()
        v = [round(self.ctverice(x, z, u, H, T), 1) for x, z, u in CTVERICE]
        for q in STOZARY:
            self.stozar(*q)
        self.zvonicka()
        self.ostatni()
        self.tobogany()
        self.preliv()
        print("solárních panelů", self.solary())
        print("komíny kotelen, výšky", v, "stožárů", len(STOZARY), "tobogánů", len(PRUH))
