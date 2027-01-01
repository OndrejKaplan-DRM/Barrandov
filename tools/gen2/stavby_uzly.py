"""Stavby víceúrovňových uzlů z tools/uzly/resic.py: schodiště, zapuštěné rampy, podchody, pilíře a průchody domy."""
import json
import numpy as np
import schodiste
import shapely
from scipy.spatial import cKDTree
from volne_prizemi import WEB, nacti_vchody, sirka_vrat, useky_sten, zadni_stena
from shapely import STRtree
from spolecne import vystup

YO = .12                                                 # chodník a trávník leží v síti povrchu o obrubník výš než výškové pole
BETON, SVETLY, TMAVY, KOV = (172, 168, 159), (190, 186, 176), (128, 125, 118), (92, 98, 102)

_V = []


def u_vchodu(r):
    """Rameno, které zaměření kreslí tam, kde má svou podestu a schody už vchod (vchody.js): dvoje schody přes sebe."""
    if not _V:
        with open(WEB + "vchody.json", encoding="utf-8") as f:
            _V.append(np.array([(v[0], v[1], v[3]) for v in json.load(f)["v"] if v[4] in (0, 3)]))
    V, m = _V[0], (np.asarray(r["a"], float) + np.asarray(r["b"], float)) / 2
    dx, dz, c, s = m[0] - V[:, 0], m[1] - V[:, 1], np.cos(V[:, 2]), np.sin(V[:, 2])
    return bool(((np.abs(dx * c - dz * s) < 1.9) & (np.abs(dx * s + dz * c - 1.2) < 2.2)).any())


class Uzly:
    """S = modul stavby (sdílí stavitele, překážky a pochozí plochy)."""

    def __init__(self, S, R):
        self.S, self.G, self.R = S, S.G, R
        self.osy = []                                    # podchody pro osvětlení: x0, z0, x1, z1, y0, y1, výška, půl šířky

    def zem(self, x, z):
        return self.S.zem(np.asarray(x, float), np.asarray(z, float)) + YO

    # --- schodiště ---
    def rameno(self, a, b, y0, y1, w, bocnice=True, madla=True):
        """Rameno od a (výška y0) do b (y1), šířka w. Stupně, bočnice, madla a pochozí rampa."""
        G = self.G
        a, b = np.asarray(a, float), np.asarray(b, float)
        if y1 < y0:
            a, b, y0, y1 = b, a, y1, y0
        L, dh = float(np.hypot(*(b - a))), y1 - y0
        n = schodiste.pocet(L, dh)
        d = (b - a) / L
        e = np.array([-d[1], d[0]])
        h, v = L / n, dh / n
        q = lambda u, s, y: np.c_[a[0] + d[0] * u + e[0] * s, np.broadcast_to(y, np.shape(u)), a[1] + d[1] * u + e[1] * s]
        k = np.arange(n)
        u0, u1, ya, yb = k * h, (k + 1) * h, y0 + k * v, y0 + (k + 1) * v
        with self.S.zblizka():
            G.b(BETON, "beton")
            G.ctyrky(q(u0, -w / 2, ya - .02), q(u0, w / 2, ya - .02), q(u0, w / 2, yb), q(u0, -w / 2, yb))         # podstupnice
            G.b(tuple(min(255, c + 8) for c in BETON), "beton")
            G.ctyrky(q(u0, -w / 2, yb), q(u0, w / 2, yb), q(u1, w / 2, yb), q(u1, -w / 2, yb))                       # stupnice
        g = shapely.Polygon([a - e * w / 2, a + e * w / 2, b + e * w / 2, b - e * w / 2])
        self.S.pochozi(g, lambda x, z: y0 + ((x - a[0]) * d[0] + (z - a[1]) * d[1]) / L * dh + v * .5)
        for s in (-1, 1):
            if bocnice:
                t = np.array([0, L])
                P = lambda o, y: q(t, s * (w / 2 + o), y)
                r = y0 + t / L * dh
                G.b(SVETLY, "beton")
                A = (P(0, r - .1), P(0, r + v + .07), P(.17, r + v + .07), P(.17, r - .55))
                for m in range(3):
                    f = (A[m][:1], A[m][1:], A[m + 1][1:], A[m + 1][:1])
                    G.ctyrky(*(f if s < 0 else f[::-1]))
                for i in (0, 1):
                    c = [A[m][i] for m in range(4)]
                    G.ctyr(*(c if (i == 0) == (s > 0) else c[::-1]))
            if madla and dh > .75:
                o = w / 2 + (.085 if bocnice else -.07)
                p, r_ = a + e * s * o, b + e * s * o
                m = max(1, int(round(L / 1.6)))
                U = np.linspace(0, 1, m + 1)
                with self.S.zblizka():
                    G.b(KOV, "kov")
                    G.trubka(np.array([[p[0] - d[0] * .25, y0 + .95, p[1] - d[1] * .25], [p[0], y0 + .97, p[1]], [r_[0], y1 + .97, r_[1]], [r_[0] + d[0] * .25, y1 + .97, r_[1] + d[1] * .25]]), .022, 7)
                    if bocnice:
                        for t_ in U:
                            c = p + (r_ - p) * t_
                            y = y0 + dh * t_
                            G.trubka([[c[0], y + .02, c[1]], [c[0], y + .97, c[1]]], .018, 6)
                        G.trubka([[p[0], y0 + .52, p[1]], [r_[0], y1 + .52, r_[1]]], .013, 5)
                if bocnice:
                    self.S.prekazka(np.array([p, r_]), np.array([y0 - .3, y1 - .3]), np.array([y0 + 1., y1 + 1.]))
        return n

    def schodiste(self):
        n = 0
        R = [r for r in self.R["ramena"] if not u_vchodu(r)]
        print("ramena schodů", len(R), "vynechaná před vchody", len(self.R["ramena"]) - len(R))
        for r in R:
            n += self.rameno(r["a"], r["b"], r["y0"] + YO, r["y1"] + YO, max(.8, r["w"] - .04))
        P = [(q, y) for g, y in self.R["podesty"] for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > .05]   # podesta rozdělená domem jsou dvě
        tR, tP = STRtree([r["obrys"].buffer(.12) for r in R]), STRtree([g for g, _ in P])
        for i, (g, y) in enumerate(P):                   # zábradlí na volných okrajích podest
            c = shapely.get_coordinates(shapely.segmentize(g.exterior if not g.exterior.is_ccw else shapely.reverse(g.exterior), .4))
            m = (c[:-1] + c[1:]) / 2
            d = np.diff(c, axis=0)
            nn = np.c_[-d[:, 1], d[:, 0]] / np.maximum(np.hypot(*d.T), 1e-9)[:, None]
            nn *= np.where(shapely.contains_xy(g, *(m + nn * .08).T), -1, 1)[:, None]
            v = m + nn * .30
            volno = (y + YO - self.zem(*v.T) > .45)
            for t, k in ((tR, None), (tP, i)):
                a, b = t.query(shapely.points(v), predicate="within")
                volno[a[b != k] if k is not None else a] = False
            for a, b, je in self.S.useky(volno):
                if je and b - a > 1:
                    Q = c[a:b + 1] - np.r_[nn[a:b], nn[b - 1:b]] * .07
                    self.S.zabradli_trubky(Q, .98, KOV, 1.5, 2, y=lambda x, z, y=y: np.full(len(x), y + YO))
        print("schodiště: ramen", len(R), "stupňů", n, "podest", len(P))

    # --- zapuštěné rampy ---
    def bez_vstupu(self, q, y, v, a, b):
        """Úseky (od, do) stěny zářezu bez míst, kde za ní vede chodník v úrovni dna."""
        if b - a < 1.5:
            return [(a, b)]
        if not hasattr(self, "chod"):
            self.chod = shapely.STRtree([p for d, _, p in vystup("plochy.pkl") if d in ("chodnik", "zpevnena") and p.area > 6])
        t = np.arange(a, b + .01, .25)
        P = q(t, v)
        je = np.zeros(len(t), bool)
        je[np.unique(self.chod.query(shapely.points(P), predicate="within")[0])] = True
        je &= self.zem(*P.T) - y(t) < .35
        o, od = [], a
        for i, j, m in self.S.useky(je):
            if m and t[min(j, len(t) - 1)] - t[i] > 1.4:
                o.append((od, t[i]))
                od = t[min(j, len(t) - 1)]
        return [k for k in [*o, (od, b)] if k[1] - k[0] > .12]

    def zarez(self, z, w, h):
        G = self.G
        U = np.array([b[0] for b in z["profil"]])
        Y = np.array([b[1] for b in z["profil"]]) + YO
        q = lambda u, v: z["o"] + z["e"] * np.asarray(u, float)[..., None] + z["n"] * v
        y = lambda u: np.interp(u, U, Y)
        for (a, ya, dr), (b, yb, _) in zip(z["profil"][:-1], z["profil"][1:]):
            if dr == "schody":
                s = (z["v0"] + z["v1"]) / 2
                self.rameno(q(a, s), q(b, s), ya + YO, yb + YO, z["v1"] - z["v0"], bocnice=False, madla=False)
        tl = .30
        celo = z.get("strana", 0) == 0
        for v, sm in ((z["v0"], -1), (z["v1"], 1)):
            u = np.r_[np.arange(z["u0"] - tl, z["u1"], 1.), z["u1"]]
            ven = np.max([self.zem(*q(u, v + sm * o).T) for o in (.7, 1.3)], 0)
            top = np.maximum(self.S.koruna(q(u, v), ven, tol=.12) + 1.02, y(u) + 1.0)
            K = [(u[0], u[-1])]
            if sm == z.get("strana"):                    # otvor do tubusu
                m0, m1 = z["um"] - w / 2, z["um"] + w / 2
                K = [(u[0], m0), (m1, u[-1])]
                t = np.array([m0, m1])
                self.S.zed(q(t, v + sm * tl / 2), np.full(2, y(z["um"]) + h), np.interp(t, u, top), tl, BETON)
            K = [k for a, b in K for k in self.bez_vstupu(q, y, v + sm * .7, a, b)]      # kde podél zářezu vede druhý chodník ve stejné výšce, stěna není
            for a, b in K:
                if b - a < .12:
                    continue
                t = np.r_[a, u[(u > a + .05) & (u < b - .05)], b]
                self.S.zed(q(t, v + sm * tl / 2), y(t) - .3, np.interp(t, u, top), tl, BETON)
            t = np.r_[U[(U > z["u0"] + .2)], z["u1"]]    # madlo na zdi
            t = np.unique(np.r_[z["u0"] + .3 if sm != z.get("strana") else z["um"] + w / 2 + .2, t[t > (z["u0"] + .3 if sm != z.get("strana") else z["um"] + w / 2 + .2)]])
            with self.S.zblizka():
                p = q(t, v - sm * .08)
                G.b(KOV, "kov").trubka(np.c_[p[:, 0], y(t) + .92, p[:, 1]], .021, 7)
        # slepé čelo
        t = np.array([z["v0"], z["v1"]])
        p = np.array([z["o"] + z["e"] * (z["u0"] - tl / 2) + z["n"] * v for v in t])
        ven = float(np.max(self.zem(*(p - z["e"] * .8).T)))
        if celo:
            s = (z["v0"] + z["v1"]) / 2
            for a, b in ((z["v0"], s - w / 2), (s + w / 2, z["v1"])):
                if b - a > .1:
                    r = np.array([z["o"] + z["e"] * (z["u0"] - tl / 2) + z["n"] * v for v in (a, b)])
                    self.S.zed(r, np.full(2, y(z["u0"]) - .3), np.full(2, ven + 1.02), tl, BETON)
            r = np.array([z["o"] + z["e"] * (z["u0"] - tl / 2) + z["n"] * v for v in (s - w / 2, s + w / 2)])
            self.S.zed(r, np.full(2, y(z["u0"]) + h), np.full(2, ven + 1.02), tl, BETON)
        else:
            self.S.zed(p, np.full(2, y(z["u0"]) - .3), np.full(2, ven + 1.02), tl, BETON)

    # --- tubusy ---
    def tubus(self, p):
        """Přímý tubus mezi oběma ústími; konce zařízne podle zdí ramp."""
        G, w, h = self.G, p["w"], p["h"]
        K = p["konce"]
        A, B = np.asarray(K[0]["bod"], float), np.asarray(K[1]["bod"], float)
        t = (B - A) / np.linalg.norm(B - A)
        n = np.array([-t[1], t[0]])
        roh, Y = [], []
        for k, E, s in ((K[0], A, -1), (K[1], B, 1)):
            e = np.asarray(k["zarezy"][0]["e"]) if k["typ"] == "zarez" and k["zarezy"][0].get("strana") else n
            e = e * np.sign(e @ n) if abs(e @ n) > .3 else n
            o = w / 2 / abs(e @ n)
            roh.append((E - e * o, E + e * o))
            Y.append(k["y"] + YO)
        (a0, a1), (b0, b1) = roh                         # a0–b0 je stěna na straně −n
        L = float(np.linalg.norm(B - A))
        m = max(1, int(L / 4))
        s = np.linspace(0, 1, m + 1)[:, None]
        P, Q = a0 + (b0 - a0) * s, a1 + (b1 - a1) * s
        y = Y[0] + (Y[1] - Y[0]) * s[:, 0]
        v = lambda X, o: np.c_[X[:, 0], y + o, X[:, 1]]
        obklad = 1.35 if not p["auto"] else 0.
        for X, r in ((P, 1), (Q, -1)):
            if obklad:
                G.b((146, 152, 146), "panel")
                f = (v(X, -.05)[:-1], v(X, -.05)[1:], v(X, obklad)[1:], v(X, obklad)[:-1])
                G.ctyrky(*(f if r > 0 else f[::-1]))
            G.b(SVETLY, "beton")
            f = (v(X, obklad - (0 if obklad else .05))[:-1], v(X, obklad - (0 if obklad else .05))[1:], v(X, h)[1:], v(X, h)[:-1])
            G.ctyrky(*(f if r > 0 else f[::-1]))
            self.S.prekazka(X, y - .5, y + h)
        G.b((158, 155, 147), "beton").ctyrky(v(P, h)[:-1], v(P, h)[1:], v(Q, h)[1:], v(Q, h)[:-1])
        G.b((120, 118, 113), "asfalt").ctyrky(v(P, .012)[:-1], v(Q, .012)[:-1], v(Q, .012)[1:], v(P, .012)[1:])
        l2 = float((B - A) @ (B - A))
        x = t * .9                                       # podlaha přesahuje ústí, ať mezi rampou a tubusem není díra
        self.S.pochozi(shapely.Polygon([a0 - x, a1 - x, b1 + x, b0 + x]), lambda x, z: Y[0] + (Y[1] - Y[0]) * np.clip(((x - A[0]) * (B - A)[0] + (z - A[1]) * (B - A)[1]) / l2, 0, 1) + .012)
        for u in np.arange(2.5, L - 1., 5.):
            c = A + t * u
            G.b((255, 246, 228), "svitidlo").kvadr([c[0], Y[0] + (Y[1] - Y[0]) * u / L + h - .10, c[1]], t, 1.25, .10, .16, dno=True)
        self.osy.append([A[0], A[1], B[0], B[1], Y[0], Y[1], h, w / 2 + .1])
        for k, E, s in ((K[0], A, -1), (K[1], B, 1)):
            if k["typ"] == "naspu":
                self.portal(E, t * s, k["y"] + YO, w, h)

    def portal(self, E, t, y, w, h):
        """Čelní zeď portálu v náspu s křídly podél cesty."""
        n = np.array([-t[1], t[0]])
        g = float(np.max(self.zem(*(E - t * np.array([[1.5], [3.]])).T)))
        top = max(y + h + .55, min(g + .6, y + h + 2.2))
        for a, b, y0 in ((-w / 2 - .55, -w / 2, y - .4), (w / 2, w / 2 + .55, y - .4), (-w / 2, w / 2, y + h)):
            P = np.array([E - t * .16 + n * a, E - t * .16 + n * b])
            self.S.zed(P, np.full(2, y0), np.full(2, top), .32, BETON, rimsa=False)
        P = np.array([E - t * .16 - n * (w / 2 + .65), E - t * .16 + n * (w / 2 + .65)])
        with self.S.zblizka():
            self.S.zabradli_trubky(P, 1.0, KOV, 1.8, 2, y=lambda x, z: np.full(len(x), top + .05))
        self.S.zed(P, np.full(2, top - .02), np.full(2, top + .12), .44, SVETLY, rimsa=False)
        for s in (-1, 1):                                # křídla
            u = np.linspace(0, 3.6, 4)
            Q = E + t * u[:, None] + n * s * (w / 2 + .62)
            te = self.zem(*(Q + n * s * .8).T)
            hor = np.minimum(np.linspace(top, y + .35, 4), np.maximum(te + .25, y + .3))
            self.S.zed(Q, np.full(4, y - .4), hor, .28, BETON)

    def pilir_y(self, c, g, y0, lo):
        """Pilíř tramvajové estakády: dole hranol, v posledních 3,6 m se napříč plynule rozevírá na dvojnásobek (uliční fotka c7c9f439)."""
        i = self.trat.query(c)[1]
        t = self.trat_p[min(i + 2, len(self.trat_p) - 1)] - self.trat_p[max(i - 2, 0)]
        t = t / np.hypot(*t)
        n = np.array([-t[1], t[0]])
        d = shapely.get_coordinates(g) - c
        w, h = np.abs(d @ n).max() * .96, min(np.abs(d @ t).max() * .92, 1.)
        u = np.r_[0, np.linspace(0, 1, 9)]
        y = np.r_[y0 - .6, np.maximum(lo - 3.6, y0 + .2) + (lo + .05 - np.maximum(lo - 3.6, y0 + .2)) * u[1:]]
        W = w + 1.45 * u ** 2.1
        P = lambda a, b: np.c_[c[0] + n[0] * a + t[0] * b, y, c[1] + n[1] * a + t[1] * b]
        self.G.b((176, 175, 170), "beton")
        for a, b, a2, b2 in ((W, -h, -W, -h), (-W, h, W, h), (-W, -h, -W, h), (W, h, W, -h)):
            A, B = P(a, np.full(len(y), b) if np.isscalar(b) else b), P(a2, np.full(len(y), b2) if np.isscalar(b2) else b2)
            self.G.ctyrky(A[:-1], B[:-1], B[1:], A[1:])

    # --- pilíře pod mosty ---
    def pilire(self):
        from stavby_zaklad import Trat
        T = Trat()
        self.trat_p, tr = T.P, (T.s > 3737) & (T.s < 4784)
        self.trat = cKDTree(np.where(tr[:, None], T.P, 1e7))
        G, n = self.G, 0
        for r in self.R["mosty"]:
            if r["oblast"].is_empty or not r["pilire"]:
                continue
            o = np.array(shapely.minimum_rotated_rectangle(r["obrys"]).exterior.coords)
            a, b = o[1] - o[0], o[2] - o[1]
            e = (a if np.hypot(*a) > np.hypot(*b) else b)
            e = e / np.hypot(*e)
            uzky = min(np.hypot(*a), np.hypot(*b)) < 9
            C = []
            for g in r["pilire"]:
                c = shapely.get_coordinates(g.centroid)[0]
                lo = float(r["vyska"].rozsah(c[:1], c[1:])[0][0])
                y0 = float(self.S.zem(c[0], c[1]))
                if lo - y0 < 1.2:
                    continue
                m = shapely.get_coordinates(shapely.minimum_rotated_rectangle(g))[:3]
                if self.trat.query(c)[0] < 3.5:          # estakáda do Hlubočep
                    if 4 < g.area < 14:
                        self.pilir_y(c, g, y0, lo)
                        self.S.prekazka(shapely.get_coordinates(g.exterior.simplify(.05)), y0 - 1, lo)
                    continue
                hl = .55 if uzky else .0
                G.b(SVETLY, "beton").deska(shapely.set_precision(g, .005), lo - hl + .02, lo - hl - y0 + .6)
                self.S.prekazka(shapely.get_coordinates(g.exterior.simplify(.05)), y0 - 1, lo)
                C.append((c, lo, g, m))
                n += 1
            hot = set()
            for i in range(len(C)):                      # příčník nese dvojici sloupů pod lávkou
                for j in range(i):
                    v = C[i][0] - C[j][0]
                    l = np.hypot(*v)
                    if uzky and i not in hot and j not in hot and 1.2 < l < 8 and abs(v @ e) / l < .35:
                        hot |= {i, j}
                        c, d = (C[i][0] + C[j][0]) / 2, v / l
                        lo = min(C[i][1], C[j][1])
                        s = np.hypot(*(C[i][3][1] - C[i][3][0])), np.hypot(*(C[i][3][2] - C[i][3][1]))
                        G.b(BETON, "beton").kvadr([c[0], lo - .56, c[1]], d, l + 1.5, .58, min(s) * .96 + .1, dno=True)
            for i in range(len(C)):
                if uzky and i not in hot:                # samostatný sloup: hlavice
                    c, lo = C[i][0], C[i][1]
                    G.b(BETON, "beton").kvadr([c[0], lo - .56, c[1]], [-e[1], e[0]], 1.6, .58, .7, dno=True)
        print("pilířů", n)

    # --- průchody, průjezdy a podloubí ---
    def pruchody(self):
        """Strop, sloupy a svítidla volných přízemí; stěny jsou fasády domu (volne_prizemi.py), tady jen tam, kde se dům nenašel."""
        G = self.G
        OT = vystup("otvory.pkl")
        for j, v in enumerate(self.R["pruchody"]):
            f, useky = useky_sten(v)
            yz, ys = v["pata"], v["strop"]
            G.sv = {"podloubi": 150, "vyklenek": 165, "pruchod": 105, "prujezd": 120}[v["druh"]]
            G.b((206, 202, 192), "hladka").deska(f, lambda x, z: np.full(np.shape(x), ys - .001))
            if j not in OT["steny"]:
                for a, b, _ in useky:
                    self.stena(a, b, f, yz, ys, v, v["obrys"].area > 260)
            hr = shapely.union_all([shapely.LineString(h) for h in v["hrany"]])
            for q in self.sloupy(v, f, hr):
                G.b((150, 147, 140), "beton").kvadr([q[0], yz - .6, q[1]], [1, 0], .38, ys - yz + .6, .38)
                self.S.prekazka(np.array([[q[0] - .19, q[1] - .19], [q[0] + .19, q[1] - .19], [q[0] + .19, q[1] + .19], [q[0] - .19, q[1] + .19], [q[0] - .19, q[1] - .19]]), yz - 1, ys)
            if f.area > 12:
                m = f.representative_point()
                G.sv = 255
                G.b((255, 246, 228), "svitidlo").kvadr([m.x, ys - .09, m.y], [1, 0], .5, .08, .5, dno=True)
            G.sv = 255
        print("průchodů a podloubí", len(self.R["pruchody"]), "ostění", self.osteni(OT["otvory"], OT["steny"]), "dveří ve výklencích", self.dvere_vyklenku())

    def osteni(self, Z, barvy):
        """Ostění otvoru ve stěně v barvě domu: zakryje spáru mezi stěnou a vnitřkem průchodu (3D model a obrys z mapy se liší o centimetry)."""
        Z = sorted(Z, key=lambda z: -z[3])
        hotovo, n = [], 0
        for j, ex, nv, d, a, b, u0, u1, ys in Z:
            if b - a < .8 or any(j == q[0] and np.dot(nv, q[1]) > .97 and min(b, q[3]) - max(a, q[2]) > .4 and abs(d - q[4]) < 1.2 for q in hotovo):
                continue
            hotovo.append((j, nv, a, b, d))
            ex, nv = np.array(ex), np.array(nv)
            yz, G = self.R["pruchody"][j]["pata"], self.G
            P = lambda u, o, y: [ex[0] * u + nv[0] * (d + o), y, ex[1] * u + nv[1] * (d + o)]
            G.sv = 190
            G.b(tuple(int(c * .93) for c in barvy.get(j, (172, 168, 160))), "hladka")
            s = .17 if self.R["pruchody"][j]["sirka"] > .78 else .09        # ústupek pod arkýřem má jen tenkou hranu
            o = .02 if s > .1 else .0
            for u, kraj in ((a - .04 + s / 2, a > u0 + .12), (b + .04 - s / 2, b < u1 - .12)):
                if kraj:
                    G.kvadr(P(u, o - .29, yz - .6), ex, s, ys - yz + .6, .60)
            G.kvadr(P((a + b) / 2, o - .29, ys - s * .6), ex, b - a, s * .6 + .03, .60, dno=True)
            n += 1
        self.G.sv = 255
        return n

    def dvere_vyklenku(self):
        """Výklenek bez adresního vchodu má v zadní stěně provozní dveře, jinak by to byla slepá díra."""
        vch, n = nacti_vchody(), 0
        for v in self.R["pruchody"]:
            f, U = useky_sten(v)
            i = zadni_stena(v, f, U, vch)
            if i is None:
                continue
            a, b, q = U[i]
            s, d = (a + b) / 2, np.array([-q[1], q[0]])
            yz, h, G = v["pata"], min(2.08, v["strop"] - v["pata"] - .12), self.G
            A = lambda u, o, y: [s[0] + d[0] * u + q[0] * o, y, s[1] + d[1] * u + q[1] * o]
            G.sv = 150
            w = sirka_vrat(v, float(np.hypot(*(b - a))))
            if w:                                        # sekční vrata s prolisy po půl metru a proskleným pásem
                hv, bv = min(3.4, v["strop"] - yz - .14), [(168, 172, 174), (120, 126, 130), (186, 182, 172)][n % 3]
                G.b((70, 74, 78), "kov").ctyr(A(-w / 2 - .07, .012, yz), A(w / 2 + .07, .012, yz), A(w / 2 + .07, .012, yz + hv + .07), A(-w / 2 - .07, .012, yz + hv + .07))
                m = max(4, int(round(hv / .5)))
                for q_ in range(m):
                    y0, y1 = yz + hv * q_ / m + .012, yz + hv * (q_ + 1) / m
                    G.b(bv if q_ != m - 2 else (46, 54, 60), "kov" if q_ != m - 2 else "hladka").ctyr(A(-w / 2, .035, y0), A(w / 2, .035, y0), A(w / 2, .035, y1), A(-w / 2, .035, y1))
                n += 1
                continue
            for u0, u1, y0, y1, o, barva in ((-.54, .54, 0, h + .06, .012, (92, 96, 99)), (-.47, .47, .03, h, .03, [(74, 84, 88), (112, 116, 118), (96, 72, 54)][n % 3]), (.33, .37, .95, 1.12, .06, (196, 198, 200))):
                G.b(barva, "kov").ctyr(A(u0, o, yz + y0), A(u1, o, yz + y0), A(u1, o, yz + y1), A(u0, o, yz + y1))
            n += 1
        self.G.sv = 255
        return n

    def stena(self, a, b, f, yz, ys, v, nova):
        """Zeď přízemí za podloubím; u delších obchodních a bytových domů s výkladci a dveřmi."""
        G = self.G
        L = float(np.hypot(*(b - a)))
        if L < .05:
            return
        d = (b - a) / L
        n = np.array([-d[1], d[0]])
        if not f.contains(shapely.Point((a + b) / 2 + n * .05)):
            a, b, d, n = b, a, -d, -n
        A = lambda u, o, y: [a[0] + d[0] * u + n[0] * o, y, a[1] + d[1] * u + n[1] * o]
        G.b((186, 180, 167) if not nova or v["druh"] != "podloubi" else (150, 141, 129), "hladka")
        G.ctyr(A(L, 0, yz - .6), A(0, 0, yz - .6), A(0, 0, ys), A(L, 0, ys))
        if v["druh"] in ("podloubi", "pruchod") and L > 6 and v["obrys"].area > 160:
            k = int((L - 1) // 3.6)
            for i in range(k):
                u = L / k * (i + .5)
                dv = i % 4 == 1
                s, h0, h1 = (1.0, .0, 2.15) if dv else (2.3, .45 if i % 3 else .1, 2.35)
                G.b((52, 54, 57), "kov").ctyr(A(u + s / 2 + .06, .02, yz + h0), A(u - s / 2 - .06, .02, yz + h0), A(u - s / 2 - .06, .02, yz + h1 + .06), A(u + s / 2 + .06, .02, yz + h1 + .06))
                G.b((24, 29, 33), "hladka").ctyr(A(u + s / 2, .03, yz + h0 + .06), A(u - s / 2, .03, yz + h0 + .06), A(u - s / 2, .03, yz + h1), A(u + s / 2, .03, yz + h1))

    def sloupy(self, v, f, hr):
        """Zaměřené sloupy, jinak pravidelný rozestup podél otevřené hrany podloubí."""
        if len(v["sloupy"]):
            return [q for q in v["sloupy"]]
        if v["druh"] != "podloubi":
            return []
        o = []
        for h in v["hrany"]:
            l = shapely.LineString(h).simplify(.05)
            c = shapely.get_coordinates(l)
            for a, b in zip(c[:-1], c[1:]):
                L = np.hypot(*(b - a))
                if L < 7:
                    continue
                d = (b - a) / L
                n = np.array([-d[1], d[0]])
                n = n if f.contains(shapely.Point((a + b) / 2 + n * .3)) else -n
                k = max(1, int(round(L / 6.)))
                o += [a + d * L * i / k + n * .24 + d * (.24 if i == 0 else -.24 if i == k else 0) for i in range(k + 1)]
        return o

    def dvory(self):
        """Zábradlí na hraně dvora nad garáží: tam, kde je pod ním opěrná zeď, nestojí u ní dům a nevede schodiště."""
        if not self.R.get("dvory"):
            return
        domy = shapely.STRtree(shapely.make_valid(np.array([q[0] for q in vystup("budovy.pkl")["strechy"]], object)))
        schody = shapely.union_all([r["obrys"] for r in self.R["ramena"]])
        for d in self.R["dvory"]:
            c = shapely.get_coordinates(shapely.segmentize(d["g"].buffer(-.18, join_style="mitre").exterior, 1.))
            m, e = (c[:-1] + c[1:]) / 2, np.diff(c, axis=0)
            n = np.c_[e[:, 1], -e[:, 0]] / np.maximum(np.hypot(*e.T), 1e-9)[:, None]
            n *= np.where(shapely.contains_xy(d["g"], *(m + n * .6).T), -1, 1)[:, None]
            b = shapely.points(m)
            volno = (d["y"] - self.zem(*(m + n * 1.7).T) > .7) & (shapely.distance(b, schody) > .9)
            volno[domy.query(b, predicate="dwithin", distance=.8)[0]] = False
            for i, j, v in self.S.useky(volno):
                if v and j - i > 1:
                    with self.S.zblizka():
                        self.S.zabradli_trubky(c[i:j + 1], 1.05, KOV, 1.9, 3, y=lambda x, z, y=d["y"]: np.full(len(x), y + .02))

    def vse(self):
        self.schodiste()
        for p in self.R["podchody"]:
            for k in p["konce"]:
                for z in k.get("zarezy", ()):
                    self.zarez(z, p["w"], p["h"])
            self.tubus(p)
        print("podchodů", len(self.R["podchody"]))
        self.pilire()
        self.pruchody()
        self.dvory()
        return [[round(float(x), 2) for x in o] for o in self.osy]
