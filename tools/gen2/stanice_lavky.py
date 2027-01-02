"""Lávky a plachty zastávek tramvaje: vstup na lávku od Tilleho náměstí, plachty K Barrandovu na příhradových stožárech a lávka na dvou obloucích."""
import numpy as np
import shapely

from stanice_barvy import CERVENA, MODRA, plocha_ocel
from stavby_zaklad import G, prekazka, zblizka

class Lavky:
    """Část třídy Stanice (stanice_foto.py): používá self.T (trať), self.V (tvary zastávek) a její pomocné funkce."""

    # --- vstup na lávku od Tilleho náměstí ---
    def vstup_lavky(self):
        """Dva pruhované sloupy s koulí, nad nimi oblouková střecha z průsvitných desek; po stranách kryty schodů na stožárech s lany."""
        T, V = self.T, self.V
        zem = lambda s, e: float(V.vyska(*V.xz([(s, e)])[0])) + .12

        def klenba(s0, s1, e0, e1, h, vz, n=9, ne=6):
            """Valená střecha: oblouk přes s, podélně podél e; h = výška paty, vz = vzepětí."""
            u = np.linspace(0, 1, n)
            E = np.linspace(e0, e1, ne)
            Q = np.array([T.bod(s0 + (s1 - s0) * u, np.full(n, e), 0.) * [1, 0, 1] + np.c_[u * 0, h + vz * np.sin(np.pi * u) ** .9, u * 0] for e in E])
            G.b((206, 190, 188), "plexi")
            for i in range(n - 1):
                G.ctyrky(Q[:-1, i], Q[1:, i], Q[1:, i + 1], Q[:-1, i + 1])
            G.b(CERVENA, "kov")
            t = T.bod(s0, e1) - T.bod(s0, e0)
            t /= np.linalg.norm(t)
            for k, q in enumerate(Q):
                plocha_ocel(q - [0, .05, 0], t, .22 if k in (0, ne - 1) else .11, .06)
            for i in range(n):
                G.trubka(Q[:, i] - [0, .03, 0], .03 if 0 < i < n - 1 else .06, 6)
            return Q
        y = zem(2357.7, 12.)
        for s in (2354.9, 2360.7):                       # pruhované sloupy
            p = T.bod(s, 10.75) * [1, 0, 1]
            for k in range(12):
                G.b((236, 236, 232) if k % 2 else (26, 26, 28), "omitka").trubka([p + [0, y + k * .31, 0], p + [0, y + (k + 1) * .31, 0]], .34, 18)
            G.b(CERVENA, "kov").trubka([p + [0, y + 3.72, 0], p + [0, y + 4.3, 0]], .345, 18)
            t = np.linspace(-.5, .5, 9) * np.pi
            G.trubka(np.c_[np.zeros(9), np.sin(t) * .42, np.zeros(9)] + p + [0, y + 4.66, 0], np.maximum(np.cos(t) * .42, .01), 16)
            prekazka(np.array([p[[0, 2]] - .3, p[[0, 2]] + .3]), y - 1, y + 4)
            for d in (-1.9, 1.9):                        # šikmé vzpěry střechy
                plocha_ocel([p + [0, y + 4.8, 0], T.bod(s, 10.75 + d) * [1, 0, 1] + [0, y + 6.3, 0]], self.smer(s), .20, .08)
        klenba(2353.6, 2362., 8.4, 14.6, y + 5.9, 2.3, n=13, ne=8)
        G.b((70, 74, 76), "drat")
        for s0, n in ((2338.2, 3), (2361.7, 3)):          # kryty nad schody: tři klenby, stožár s lany uprostřed každé
            for k in range(n):
                a, b = s0 + k * 5.35, s0 + (k + 1) * 5.35
                e1 = 11.1 if not (a < 2354 < b + 1) else 9.6
                klenba(a, b, 4.7, e1, y + 2.65, 1.05)
                m, e = (a + b) / 2, 7.62
                p = T.bod(m, e) * [1, 0, 1]
                yz = zem(m, 8.9) if e > 7.3 else y
                G.b(CERVENA, "kov").trubka([p + [0, min(yz, y) - .3, 0], p + [0, y + 3.6, 0], p + [0, y + 6.1, 0]], .11, 10)
                G.trubka([p + [0, y + 6.1, 0], p + [0, y + 6.7, 0]], .035, 6)
                plocha_ocel([T.bod(m, 4.9) * [1, 0, 1] + [0, y + 3.35, 0], p + [0, y + 3.2, 0], T.bod(m, e1 - .2) * [1, 0, 1] + [0, y + 3.35, 0]], self.smer(m), np.array([.12, .34, .12]), .10)
                G.b((70, 74, 76), "drat")
                for c, f in ((a, 5.), (b, 5.), (a, e1 - .3), (b, e1 - .3)):
                    G.trubka([p + [0, y + 6., 0], T.bod(c, f) * [1, 0, 1] + [0, y + 2.7, 0]], .010, 4)
                prekazka(np.array([p[[0, 2]] - .12, p[[0, 2]] + .12]), y - 1, y + 3)

    # --- K Barrandovu: plachty na příhradových stožárech a lávka na dvou obloucích ---
    def stozar(self, pata, vrch, r=.50):
        """Příhradový stožár ze tří trubek, nahoře se sbíhají."""
        a, b = np.asarray(pata, float), np.asarray(vrch, float)
        d = (b - a) / np.linalg.norm(b - a)
        u = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        n = max(4, int(np.linalg.norm(b - a) / 1.05))
        t = np.linspace(0, 1, n + 1)
        R = r * (1 - t) + .07 * t
        N = [a + (b - a) * t[:, None] + (u * np.cos(w) + v * np.sin(w)) * R[:, None] for w in (0, 2.0944, 4.1888)]
        G.b(MODRA, "kov")
        for q in N:
            G.trubka(q[[0, n // 2, n]], .055, 7)
        with zblizka():
            for i in range(1, n):
                for k in range(3):
                    G.trubka([N[k][i], N[(k + 1) % 3][i]], .024, 5)
                    if i % 2:
                        G.trubka([N[k][i], N[(k + 1) % 3][i + 1]], .018, 4)

    def plachta(self, strana):
        """Napnutá membrána: okraje prověšené mezi stožáry, dva trubkové oblouky u lávky a čtyři vytažené kužely; výška z Laplaceovy rovnice."""
        from scipy.spatial import Delaunay
        V, sc = self.V, 2819.5
        # (s − střed, e, výška nad horním terénem) – polovina obrysu, druhá je zrcadlová
        if strana < 0:
            vnit, vnej = [(22.7, -9., 2.9), (15.5, -8.4, 3.5), (11.5, -10., 3.8), (4.5, -12.7, 4.0)], [(8., -20.6, 4.2), (15.5, -16.9, 3.7), (19., -12.4, 3.3)]
            oblouk, velky, vrcholy = (-10.5, 5.9), (-24.2, 8.2), [(15.8, -10.9, 5.7), (9.9, -15.1, 6.9)]
        else:
            vnit, vnej = [(22.7, 6.5, 2.9), (15.5, 6.1, 3.5), (11.6, 8.3, 3.8), (4.5, 11.7, 4.0)], [(8., 18.6, 4.2), (15.5, 14.7, 3.7), (19., 10.3, 3.3)]
            oblouk, velky, vrcholy = (9.6, 5.9), (22.4, 8.2), [(16.1, 9.1, 5.7), (9.9, 13.6, 6.9)]
        y0 = float(np.median(V.vyska(*V.xz([(sc + d, e) for d in (-9, 0, 9) for e in ((-20., -18.) if strana < 0 else (16., 18.))]).T))) + .1

        def usek(a, b, n, pr, ven=None):
            """Okraj mezi dvěma stožáry: prověšení dovnitř plachty (pr) nebo oblouk trubky."""
            a, b = np.array(a, float), np.array(b, float)
            t = np.linspace(0, 1, n, endpoint=False)[:, None]
            q = a + (b - a) * t
            if ven is None:
                d = b[:2] - a[:2]
                m = np.array([-d[1], d[0]]) / np.hypot(*d)
                m *= np.sign(((np.array([0., -15. if strana < 0 else 13.]) - (a[:2] + b[:2]) / 2) * m).sum())
                q[:, :2] += m * (pr * np.hypot(*d) * 4 * t * (1 - t))
                q[:, 2] -= (.16 * np.hypot(*d) * t * (1 - t))[:, 0]
            else:
                w = np.sin(np.pi * t[:, 0])
                q[:, 1] = q[:, 1] + (ven[0] - (a[1] + b[1]) / 2) * w
                q[:, 2] = q[:, 2] + (ven[1] - (a[2] + b[2]) / 2) * w ** .8
            return q
        zr = lambda p: (-p[0], *p[1:])
        L = [zr(p) for p in vnit] + vnit[::-1] + vnej[::-1] + [zr(p) for p in vnej]
        Q, tr = [], []
        for i, (a, b) in enumerate(zip(L, L[1:] + L[:1])):
            n = max(5, int(np.hypot(b[0] - a[0], b[1] - a[1]) / .7))
            o = oblouk if i == 3 else velky if i == 10 else None
            q = usek(a, b, n, .115, o)
            if o:
                tr.append(np.r_[q, [b]])
            Q.append(q)
        Q = np.concatenate(Q)
        g = shapely.Polygon(Q[:, :2])
        x0, z0, x1, z1 = g.bounds
        m = np.stack(np.meshgrid(np.arange(x0, x1, .75), np.arange(z0, z1, .65)), -1)
        m[::2, :, 0] += .37
        m = m.reshape(-1, 2)
        m = m[shapely.contains_xy(g.buffer(-.34), *m.T)]
        vr = np.array([q for p in vrcholy for q in (p, zr(p))])
        m = m[np.hypot(*(m[:, None] - vr[None, :, :2]).transpose(2, 0, 1)).min(1) > .55]
        kr = np.array([[p[0] + .34 * np.cos(w), p[1] + .34 * np.sin(w), p[2]] for p in vr for w in np.arange(0, 6.2, .7854)])      # kroužek na špičce kužele
        P = np.r_[Q, kr, np.c_[m, np.full(len(m), 5.)]]
        k = len(Q) + len(kr)
        D = Delaunay(P[:, :2]).simplices
        c = P[D][:, :, :2].mean(1)
        D = D[shapely.contains_xy(g, *c.T) & (np.hypot(*(c[:, None] - vr[None, :, :2]).transpose(2, 0, 1)).min(1) > .30)]
        from scipy.sparse import coo_matrix, diags
        from scipy.sparse.linalg import spsolve
        e = np.unique(np.sort(np.r_[D[:, [0, 1]], D[:, [1, 2]], D[:, [2, 0]]], 1), axis=0)
        A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(P),) * 2).tocsr()
        M = diags(np.asarray(A.sum(1)).ravel()) - A
        P[k:, 2] = spsolve(M[k:, k:].tocsc(), -M[k:, :k] @ P[:k, 2])
        S = V.xz(np.c_[sc + P[:, 0], P[:, 1]])
        X = np.c_[S[:, 0], y0 + P[:, 2], S[:, 1]]
        n = np.cross(X[D[:, 1]] - X[D[:, 0]], X[D[:, 2]] - X[D[:, 0]])
        D[n[:, 1] < 0] = D[n[:, 1] < 0][:, ::-1]
        n[n[:, 1] < 0] *= -1
        N = np.zeros_like(X)
        for j in range(3):
            np.add.at(N, D[:, j], n)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        uv = np.c_[P[:, 0], P[:, 1]]
        G.b((232, 231, 222), "plachta").pridej(X, uv, N, D)
        G.b((176, 170, 152), "plachta").pridej(X - [0, .02, 0], uv, -N, D[:, ::-1])
        bod = lambda q: (lambda w: np.array([w[0], y0 + q[2], w[1]]))(V.xz([(sc + q[0], q[1])])[0])
        G.b((226, 228, 226), "kov")
        for q in tr:                                     # trubkové oblouky
            G.trubka([bod(v) for v in q], .15, 10)
        G.b((206, 208, 206), "kov").trubka(X[np.r_[np.arange(len(Q)), 0]], .03, 5)
        c0 = np.array([0., -15. if strana < 0 else 13.])
        T_ = []
        for i, p in enumerate(L):                        # stožáry se vyklánějí od plachty ven
            d = np.array(p[:2]) - c0
            if 4 <= i % 14 <= 4 or abs(p[0]) < 5:        # u lávky míří k ose koleje
                d = np.array([np.sign(p[0]) * .25, np.sign(-c0[1])])
            d = d / np.hypot(*d)
            h = 11.2 if abs(p[0]) == 8. else 7.4 if abs(p[0]) > 22 else 8.6
            a, b = np.array(p[:2]) + d * .35, np.array(p[:2]) + d * (2.9 if abs(p[0]) == 8. else 2.1)
            w = V.xz([(sc + a[0], a[1])])[0]
            y = float(self.zem(w[0], w[1]))
            t = bod((b[0], b[1], h))
            self.stozar([w[0], y - .2, w[1]], t, .52)
            prekazka(np.array([w - .4, w + .4]), y - 1, y + 3)
            G.b((74, 78, 84), "drat").trubka([t, bod(p)], .014, 4)
            T_.append(t)
        G.b((74, 78, 84), "drat")
        for a, b in zip(T_, T_[1:] + T_[:1]):            # obvodová lana mezi hlavami a závěsy kuželů
            G.trubka(np.array([a + (b - a) * u - [0, .5 * 4 * u * (1 - u), 0] for u in np.linspace(0, 1, 7)]), .013, 4)
        for q in vr:
            p = bod(q)
            for i in np.argsort([np.hypot(*(t - p)[[0, 2]]) for t in T_])[:3]:
                G.trubka([T_[i], p + [0, .05, 0]], .012, 4)
            G.b((60, 62, 66), "kov").trubka([p - [0, .03, 0], p + [0, .06, 0]], .36, 12)
            G.b((74, 78, 84), "drat")

    def lavka_kb(self):
        """Lávka u zastávky K Barrandovu visí na dvou bílých trubkových obloucích, nakloněných k sobě a spojených příčkami."""
        from stavby_mosty import MOSTOVKA
        M = [q for q in MOSTOVKA if q[0] == 1000172]
        if not M:
            return
        V, sc, e0, l = self.V, 2819.45, -1.45, 10.6
        p = V.xz([(sc, e0)])[0]
        y = max(float(np.max(f(p[0], p[1]))) for _, _, f in M)
        t = np.linspace(-1, 1, 33)
        R = []
        for sm in (-1, 1):
            q = V.xz(np.c_[sc + sm * (1.55 + 1.95 * np.abs(t) ** 2.2), e0 + l * t])
            R.append(np.c_[q[:, 0], y - .9 + 7.3 * (1 - t ** 2) ** .92, q[:, 1]])
            G.b((232, 234, 232), "kov").trubka(R[-1], .19, 12)
            prekazka(np.array([q[0] - .2, q[0] + .2]), y - 6, y + 2)
            prekazka(np.array([q[-1] - .2, q[-1] + .2]), y - 6, y + 2)
        k = [i for i in range(33) if R[0][i, 1] > y + 2.9]
        k = k[::3]
        for i in k:
            G.trubka([R[0][i], R[1][i]], .075, 8)
        with zblizka():
            for a, b in zip(k[:-1], k[1:]):
                G.trubka([R[0][a], R[1][b]], .04, 6)
                G.trubka([R[1][a], R[0][b]], .04, 6)
        G.b((198, 202, 204), "drat")
        for sm, r in zip((-1, 1), R):
            for i in range(4, 30, 2):
                if r[i, 1] > y + .9:
                    q = V.xz([(sc + sm * (1.72 + .9 * abs(t[i]) ** 2), e0 + l * t[i])])[0]
                    G.trubka([r[i], [q[0], y + .05, q[1]]], .014, 5)
