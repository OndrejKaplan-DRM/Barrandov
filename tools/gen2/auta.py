"""Osobní auta a dodávka vlastního návrhu (bez značek).

Tělo je vyhlazené pole vzdáleností: průnik bočního obrysu, půdorysu a průřezu + kabina; podběhy, lemy a hrany boku se přičtou k poli.
Okna, spáry, světla a mřížky se do sítě vyříznou přesně podle čar. Výstup v2/auta/<typ>.raw, zjednodušení a uložení dělá auta_lod.mjs.
Souřadnice návrhu: s = metry od předního nárazníku dozadu, y nahoru, z do strany; v souboru x = L/2 − s.
"""
import sys

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage.measure import marching_cubes

OUT = "/home/claude/barrandov/v2/auta/"
H = .0125                                                 # krok mřížky pole
LAK, CERNA, LESKC, SKLO, SVET, LAMPA, DRL, KONC, KONCB, MRIZ, GUMA, RAFEK, KOTOUC, SPZ, SPZM, SPZT, CHROM, PODBEH, CIRE = range(1, 20)


def krivka(P, n=14):
    """Hladká čára body (dostředivý Catmull–Rom); bod se třetí hodnotou 1 je ostrý roh."""
    P = [tuple(p) for p in P]
    U, a = [], [P[0]]
    for p in P[1:]:
        a.append(p)
        if len(p) > 2 and p[2]:
            U.append(a)
            a = [p]
    if len(a) > 1:
        U.append(a)
    O = []
    for u in U:
        q = np.array([p[:2] for p in u], float)
        if len(q) == 2:
            O.append(q)
            continue
        q = np.r_[[2 * q[0] - q[1]], q, [2 * q[-1] - q[-2]]]
        for i in range(1, len(q) - 2):
            p0, p1, p2, p3 = q[i - 1:i + 3]
            t = np.r_[0, np.cumsum([max(np.linalg.norm(b - a_), 1e-6) ** .5 for a_, b in ((p0, p1), (p1, p2), (p2, p3))])]
            x = np.linspace(t[1], t[2], n)[:, None]
            a1 = (t[1] - x) / (t[1] - t[0]) * p0 + (x - t[0]) / (t[1] - t[0]) * p1
            a2 = (t[2] - x) / (t[2] - t[1]) * p1 + (x - t[1]) / (t[2] - t[1]) * p2
            a3 = (t[3] - x) / (t[3] - t[2]) * p2 + (x - t[2]) / (t[3] - t[2]) * p3
            b1 = (t[2] - x) / (t[2] - t[0]) * a1 + (x - t[0]) / (t[2] - t[0]) * a2
            b2 = (t[3] - x) / (t[3] - t[1]) * a2 + (x - t[1]) / (t[3] - t[1]) * a3
            O.append((t[2] - x) / (t[2] - t[1]) * b1 + (x - t[1]) / (t[2] - t[1]) * b2)
    O = np.concatenate(O)
    return O[np.r_[True, np.linalg.norm(np.diff(O, axis=0), axis=1) > 1e-6]]


class Pole2:
    """Znaménková vzdálenost od mnohoúhelníku v rovině (záporná uvnitř), vzorkovaná po 1 cm."""

    def __init__(self, P, r=0., k=.01):
        g = shapely.Polygon(P).buffer(0)
        if r:
            g = g.buffer(-r).buffer(2 * r).buffer(-r)
        self.g, self.k = g, k
        x0, y0, x1, y1 = g.bounds
        self.o = np.array([x0 - .5, y0 - .5])
        n = np.ceil((np.array([x1, y1]) + .5 - self.o) / k).astype(int) + 1
        X, Y = np.meshgrid(self.o[0] + np.arange(n[0]) * k, self.o[1] + np.arange(n[1]) * k, indexing="ij")
        p = shapely.points(X.ravel(), Y.ravel())
        shapely.prepare(g)
        self.D = (shapely.distance(p, g.boundary) * np.where(shapely.contains(g, p), -1, 1)).reshape(X.shape)

    def __call__(self, x, y):
        return map_coordinates(self.D, [(x - self.o[0]) / self.k, (y - self.o[1]) / self.k], order=1, mode="nearest")


def smax(a, b, k):
    h = np.clip(.5 + .5 * (a - b) / k, 0, 1)
    return b * (1 - h) + a * h + k * h * (1 - h)


def smin(a, b, k):
    return -smax(-a, -b, k)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def tab(T, x):
    T = np.array(T, float)
    return np.interp(x, T[:, 0], T[:, 1])


class Sit:
    """Trojúhelníková síť s normálami a materiálem trojúhelníku."""

    def __init__(self, V, N, I, m):
        self.V, self.N, self.I = np.asarray(V, float), np.asarray(N, float), np.asarray(I, int)
        self.m = np.full(len(self.I), m) if np.isscalar(m) else np.asarray(m)

    def rozdel(self, f, mat, jen=None):
        """Rozřízne síť podél f = 0 a kladné straně dá materiál."""
        f = np.where(np.abs(f) < 1e-7, 1e-7, f)
        I, s = self.I, f[self.I] > 0
        k = s.sum(1)
        x = (k == 1) | (k == 2)
        if jen is not None:
            x &= np.isin(self.m, jen)
        if x.any():
            T, S, M = I[x], s[x], self.m[x]
            sam = np.where(S.sum(1) == 1, S.argmax(1), (~S).argmax(1))     # vrchol, který je na své straně sám
            r = np.arange(len(T))
            a, b, c = T[r, sam], T[r, (sam + 1) % 3], T[r, (sam + 2) % 3]
            E = np.sort(np.concatenate([np.c_[a, b], np.c_[a, c]]), 1)
            u, inv = np.unique(E, axis=0, return_inverse=True)
            inv = inv.ravel()
            t = (f[u[:, 0]] / (f[u[:, 0]] - f[u[:, 1]]))[:, None]
            n0 = len(self.V)
            self.V = np.r_[self.V, self.V[u[:, 0]] * (1 - t) + self.V[u[:, 1]] * t]
            nn = self.N[u[:, 0]] * (1 - t) + self.N[u[:, 1]] * t
            self.N = np.r_[self.N, nn / np.linalg.norm(nn, axis=1, keepdims=True)]
            f = np.r_[f, np.zeros(len(u))]
            p, q = n0 + inv[:len(T)], n0 + inv[len(T):]
            self.I = np.r_[I[~x], np.c_[a, p, q], np.c_[p, b, c], np.c_[p, c, q]]
            self.m = np.r_[self.m[~x], M, M, M]
        if mat is None:
            return
        g = f[self.I].sum(1) > 0
        if jen is not None:
            g &= np.isin(self.m, jen)
        self.m[g] = mat

    def pridej(self, o):
        self.I = np.r_[self.I, o.I + len(self.V)]
        self.V, self.N, self.m = np.r_[self.V, o.V], np.r_[self.N, o.N], np.r_[self.m, o.m]

    def zrcadlo(self):
        return Sit(self.V * [1, 1, -1], self.N * [1, 1, -1], self.I[:, [0, 2, 1]], self.m.copy())


# --- návrhy ---------------------------------------------------------------------------------------------------------------
def navrh(k):
    """Obrysy: tub = spodní část (bok), kab = kabina (bok), dlo = boční okna, dvere = spáry, skla vpředu a vzadu podle výšky."""
    if k in ("sedan", "kombi"):
        o = dict(L=4.69, W=1.83, H=1.47, R=.325, sf=.90, sr=3.59,
                 hor=[(.02, .52), (.035, .66), (.10, .745), (.30, .815), (.75, .905), (1.20, .975), (2.0, 1.0), (3.2, 1.025), (4.0, 1.045)],
                 kap=1.30, belt=[(1.1, .955), (2.2, .985), (3.4, 1.015), (4.69, 1.04)], svet=(.60, .735, .50, .36), konc=(.80, .985, .42, .47), spodek=.175)
        if k == "sedan":
            o["hor"] += [(4.35, 1.055), (4.60, 1.045), (4.665, .985, 1), (4.69, .80), (4.685, .55)]
            o["kab"] = [(1.02, .90), (1.24, 1.005), (1.62, 1.215), (2.02, 1.395), (2.35, 1.452), (2.70, 1.468), (3.10, 1.452), (3.50, 1.385), (3.95, 1.235), (4.33, 1.075), (4.50, .95)]
            o["dlo"] = [(1.62, .995, 1), (1.72, 1.13), (2.02, 1.305), (2.30, 1.368), (2.70, 1.385), (3.10, 1.37), (3.46, 1.30), (3.80, 1.165), (3.92, 1.075, 1), (3.4, 1.04), (2.4, 1.012)]
            o.update(zad=(1.09, 1.385), zadz=(.60, .50), dv2=3.42)
        else:
            o["hor"] += [(4.55, 1.055), (4.655, 1.02), (4.69, .84), (4.685, .55)]
            o["kab"] = [(1.02, .90), (1.24, 1.005), (1.62, 1.215), (2.02, 1.395), (2.35, 1.452), (2.75, 1.468), (3.40, 1.462), (3.95, 1.440), (4.22, 1.405, 1), (4.40, 1.24), (4.565, 1.03), (4.60, .93)]
            o["dlo"] = [(1.62, .995, 1), (1.72, 1.13), (2.02, 1.305), (2.30, 1.368), (2.80, 1.385), (3.40, 1.378), (3.95, 1.345), (4.13, 1.30), (4.24, 1.13), (4.20, 1.075, 1), (3.4, 1.04), (2.4, 1.012)]
            o.update(zad=(1.06, 1.36), zadz=(.63, .56), dv2=3.42, ližiny=(2.05, 4.10))
    elif k == "hatch":
        o = dict(L=4.10, W=1.78, H=1.46, R=.315, sf=.83, sr=3.385,
                 hor=[(.02, .52), (.03, .67), (.09, .76), (.28, .835), (.65, .92), (1.02, .985), (1.8, 1.01), (2.8, 1.035), (3.6, 1.05), (3.95, 1.05), (4.06, 1.0), (4.10, .82), (4.095, .55)],
                 kap=1.10, belt=[(.9, .965), (1.9, .995), (3.0, 1.03), (4.1, 1.06)], svet=(.625, .765, .47, .38), konc=(.80, 1.0, .44, .30), spodek=.175,
                 kab=[(.86, .90), (1.05, 1.005), (1.42, 1.215), (1.80, 1.392), (2.10, 1.446), (2.45, 1.46), (2.95, 1.450), (3.40, 1.418), (3.60, 1.385, 1), (3.80, 1.21), (3.945, 1.03), (3.98, .93)],
                 dlo=[(1.42, 1.0, 1), (1.52, 1.13), (1.80, 1.30), (2.05, 1.36), (2.45, 1.378), (2.90, 1.365), (3.22, 1.32), (3.44, 1.20), (3.40, 1.11, 1), (2.9, 1.055), (2.1, 1.022)],
                 zad=(1.06, 1.355), zadz=(.60, .53), dv2=3.06)
    elif k == "suv":
        o = dict(L=4.46, W=1.86, H=1.645, R=.352, sf=.87, sr=3.53,
                 hor=[(.02, .58), (.03, .78), (.08, .885), (.26, .975), (.70, 1.055), (1.12, 1.115), (2.0, 1.14), (3.1, 1.165), (4.0, 1.18), (4.32, 1.17), (4.43, 1.08), (4.46, .86), (4.45, .60)],
                 kap=1.20, belt=[(1.0, 1.085), (2.0, 1.115), (3.2, 1.15), (4.46, 1.18)], svet=(.76, .885, .46, .40), konc=(.92, 1.10, .40, .42), spodek=.215,
                 kab=[(.96, 1.02), (1.16, 1.13), (1.52, 1.355), (1.90, 1.555), (2.18, 1.615), (2.60, 1.638), (3.20, 1.628), (3.70, 1.590), (3.95, 1.548, 1), (4.12, 1.38), (4.30, 1.17), (4.34, 1.06)],
                 dlo=[(1.52, 1.12, 1), (1.62, 1.27), (1.92, 1.455), (2.18, 1.52), (2.60, 1.54), (3.15, 1.528), (3.58, 1.485), (3.82, 1.37), (3.80, 1.27, 1), (3.2, 1.20), (2.2, 1.145)],
                 zad=(1.20, 1.52), zadz=(.63, .55), dv2=3.24, ližiny=(1.95, 3.75), plasty=1)
    elif k == "mpv":
        o = dict(L=4.44, W=1.84, H=1.66, R=.322, sf=.90, sr=3.63,
                 hor=[(.02, .54), (.03, .70), (.08, .80), (.24, .885), (.55, .975), (.90, 1.045), (1.8, 1.065), (3.0, 1.085), (4.0, 1.10), (4.30, 1.095), (4.41, 1.02), (4.44, .84), (4.435, .56)],
                 kap=.98, belt=[(.8, 1.02), (1.9, 1.045), (3.2, 1.075), (4.44, 1.10)], svet=(.675, .825, .48, .40), konc=(.82, 1.12, .52, .22), spodek=.185,
                 kab=[(.72, .95), (.92, 1.06), (1.32, 1.315), (1.72, 1.545), (2.02, 1.625), (2.45, 1.658), (3.10, 1.652), (3.75, 1.622), (4.04, 1.582, 1), (4.20, 1.36), (4.33, 1.10), (4.36, .98)],
                 dlo=[(1.28, 1.05, 1), (1.40, 1.22), (1.72, 1.43), (2.0, 1.52), (2.45, 1.545), (3.10, 1.54), (3.70, 1.505), (3.96, 1.40), (4.03, 1.19), (3.98, 1.125, 1), (3.1, 1.095), (2.0, 1.068)],
                 zad=(1.09, 1.545), zadz=(.65, .58), dv2=3.30, ližiny=(1.85, 3.95))
    elif k == "van":
        o = dict(L=5.50, W=2.02, H=2.42, R=.345, sf=.95, sr=4.35,
                 hor=[(.02, .55), (.03, .78), (.07, .93), (.20, 1.04), (.45, 1.14), (.74, 1.22), (1.5, 1.24), (3.0, 1.24), (4.6, 1.24), (5.40, 1.24), (5.485, 1.18), (5.50, .9), (5.49, .50)],
                 kap=.80, belt=[(.6, 1.20), (5.5, 1.22)], svet=(.80, .985, .56, .36), konc=(.95, 1.55, .84, .06), spodek=.24,
                 kab=[(.56, 1.08), (.76, 1.245), (1.05, 1.62), (1.38, 2.0), (1.66, 2.21), (2.05, 2.35), (2.60, 2.405), (3.60, 2.42), (4.70, 2.415), (5.30, 2.395), (5.44, 2.34, 1), (5.475, 1.8), (5.49, 1.0)],
                 dlo=[(1.10, 1.25, 1), (1.20, 1.50), (1.46, 1.82), (1.66, 1.90), (2.06, 1.905), (2.11, 1.85), (2.11, 1.32), (2.05, 1.27, 1), (1.6, 1.245)],
                 zad=(1.38, 2.0), zadz=(.72, .68), dv2=3.35, van=1)
    o["k"] = k
    return o


def postav(k):
    T = navrh(k)
    L, W, R, hw, van = T["L"], T["W"], T["R"], T["W"] / 2, T.get("van")
    sf, sr, sp = T["sf"], T["sr"], T["spodek"]
    hor = krivka(T["hor"])
    bok = Pole2(np.r_[hor, [(L - .03, .40), (L - .10, sp + .10), (L - .35, sp + .02), (sr + .4, sp), (sf - .35, sp), (.16, sp + .015), (.05, sp + .07), (.025, .36)]], .035)
    kr = [(0, 0), (0, .40), (.012, .55), (.045, .70), (.12, .82), (.26, .915), (.48, .965), (.85, .99), (1.3, 1.), (L - 1.1, 1.), (L - .6, .985), (L - .28, .955), (L - .11, .90), (L - .035, .80), (L - .008, .62), (L, .42), (L, 0)]
    if van:
        kr = [(0, 0), (0, .45), (.03, .66), (.10, .82), (.26, .93), (.55, .98), (.95, 1.), (L - .5, 1.), (L - .12, .99), (L - .03, .955), (L, .90), (L, 0)]
    pud = krivka([(s, z * hw) for s, z in kr[1:-1]])
    pud = Pole2(np.r_[pud, pud[::-1] * [1, -1]], .02)
    vk = T["H"]
    kab = krivka(T["kab"])
    kab = Pole2(np.r_[kab, [(kab[-1, 0] - .05, .6), (kab[0, 0] + .1, .6)]], .02 if van else .045)
    ns, ny, nz = int((L + .10) / H) + 1, int((vk + .08) / H) + 1, int((hw + .30) / H) + 4
    s0, y0 = -.05, .05
    S, Y, Z = np.meshgrid(s0 + np.arange(ns) * H, y0 + np.arange(ny) * H, (np.arange(nz) - 3) * H, indexing="ij")
    A = np.abs(Z)
    q = (A / hw) ** 2
    # spodní část: obrys z boku, průřez, půdorys
    sec = [(.10, .70), (sp, .86), (sp + .05, .945), (.36, .985), (.56, 1.0), (.72, .998), (.84, .988), (.95, .965), (1.05, .935), (1.2, .89), (1.6, .75)]
    if vk > 1.55 and not van:
        sec = [(a * 1.12, b) for a, b in sec]
    if van:
        sec = [(.10, .80), (sp, .93), (.33, .975), (.6, 1.0), (1.0, 1.0), (1.25, .992), (1.7, .965), (2.1, .925), (2.42, .88)]
    dy = np.linspace(0, vk + .4, 300)
    zl = np.interp(Y, dy, gaussian_filter(hw * tab(sec, dy), 4, mode="nearest"))
    dc = (A - zl) * .985
    db = bok(S, Y + .055 * q * ss(T["kap"] + .3, T["kap"] - .5, S) + .03 * q)
    dp = pud(S, Z)
    kh = .10 if not van else .07
    tub = smax(smax(db, dc, kh), dp, .10)
    # kabina: zaoblené čelní a zadní sklo, sbíhavé boky
    st = T["kap"] + 1.35
    zab = np.where(S < st, -(.115 if not van else .10) * (A / .7) ** 2, (.075 if not van else .0) * (A / .7) ** 2)
    zab *= ss(.0, .45, np.abs(S - st))
    dk = kab(S + zab, Y + .035 * (A / .62) ** 2)
    be = tab(T["belt"], S)
    if van:
        zk = np.interp(Y, dy, gaussian_filter(hw * tab(sec, dy), 4, mode="nearest")) * tab([(.4, .90), (.9, .945), (1.6, .985), (2.2, 1.), (5.5, 1.)], S)
    else:
        t = (Y - be) / (vk - be)
        zk = hw * np.interp(t, [-.4, -.1, 0, .25, .5, .75, .9, 1.05], [.985, .955, .932, .885, .828, .762, .715, .66]) * tab([(T["kap"] - .3, .93), (T["kap"] + .4, .975), (T["kap"] + 1.1, 1.0), (L - 1.6, .995), (L - .6, .945), (L, .90)], S)
    kabina = smax(dk, (A - zk) * .95, .085 if not van else .13)
    f = smin(tub, kabina, .022 if not van else .05)
    # hrana ramene, prolis dveří, lemy blatníků
    bokm = ss(.80 * hw, .90 * hw, A)
    yl = be - (.105 if not van else .13)
    vm = ss(.35, .75, S) * ss(L - .12, L - .55, S)
    f += bokm * vm * (.0085 * np.exp(-((Y - yl + .065) / .045) ** 2) - .0050 * np.exp(-((Y - yl) / .020) ** 2))
    f += bokm * ss(sf + R + .12, sf + R + .30, S) * ss(sr - R - .12, sr - R - .30, S) * (.010 * np.exp(-((Y - .50 * vk / 1.46) / .075) ** 2) - .005 * np.exp(-((Y - .33 * vk / 1.46) / .030) ** 2))
    Rg = R + .042
    for c in (sf, sr):
        r = np.hypot(S - c, Y - R)
        f -= .013 * np.exp(-((r - Rg - .025) / .040) ** 2) * ss(.72 * hw, .86 * hw, A) * ss(sp - .02, sp + .12, Y)
        f = smax(f, -np.maximum(r - Rg, hw - .33 - A), .010)
    # zapuštěná mřížka a nárazník vpředu, vana SPZ vzadu
    ya, yb = T["svet"][0], T["svet"][1]
    if not van:
        f += .022 * ss(.12, .0, S) * ss(.56, .50, A) * ss(ya - .035, ya + .0, Y) * ss(yb + .012, yb - .02, Y)
        f += .030 * ss(.20, .0, S) * ss(.62, .54, A) * ss(sp + .07, sp + .10, Y) * ss(sp + .235, sp + .20, Y)
        f += .018 * ss(L - .14, L, S) * ss(.36, .31, A) * ss(T["konc"][0] - .05 - .13, T["konc"][0] - .035 - .11, Y) * ss(T["konc"][0] + .075, T["konc"][0] + .055, Y)
    # zpětné zrcátko
    sm, ym = T["dlo"][0][0] + (.10 if not van else .06), T["dlo"][0][1] + (.085 if not van else .17)
    zm = hw * (.985 if not van else 1.0) + .052
    b = np.array([.055, .075 if not van else .15, .105 if not van else .09])
    ro = .042
    p = [np.abs(S - sm - .06 * (A - zm)) - b[0] + ro, np.abs(Y - ym) - b[1] + ro, np.abs(A - zm) - b[2] + ro]
    zr = np.sqrt(sum(np.maximum(u, 0) ** 2 for u in p)) + np.minimum(np.maximum(np.maximum(p[0], p[1]), p[2]), 0) - ro
    no = np.maximum(np.maximum(np.abs(S - sm) - .035, np.abs(Y - ym + b[1] - .015) - .016), np.abs(A - hw * .93) - .10)
    zr = smin(zr, no, .012)
    f = np.minimum(f, zr)
    f = gaussian_filter(f, .75)
    # síť poloviny (z ≥ 0) + normály z gradientu
    g = f[:, :, 3:]
    V, I, _, _ = marching_cubes(g, 0.)
    I = I[:, [0, 2, 1]] if False else I
    G = np.gradient(f, H)
    c = V + [0, 0, 3]
    N = np.stack([map_coordinates(q_, c.T, order=1) for q_ in G], 1)
    V = V * H + [s0, y0, 0]
    for _ in range(2):                                   # dorovnání na plochu
        d = map_coordinates(f, ((V - [s0, y0, 0]) / H + [0, 0, 3]).T, order=1)
        V -= (N / np.maximum((N ** 2).sum(1, keepdims=True), .05)) * d[:, None] * .8
    V[V[:, 2] < 1e-4, 2] = 0
    N[V[:, 2] == 0, 2] = 0
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    n = np.cross(V[I[:, 1]] - V[I[:, 0]], V[I[:, 2]] - V[I[:, 0]])
    if (n * N[I[:, 0]]).sum() < 0:
        I = I[:, [0, 2, 1]]
    M = Sit(V, N, I, LAK)
    materialy(M, T)
    M.V[:, 0] = L / 2 - M.V[:, 0]
    M.N[:, 0] *= -1
    M.I = M.I[:, [0, 2, 1]]
    d = doplnky(T)
    M.pridej(d)
    o = M.zrcadlo()
    M.pridej(o)
    M.pridej(stred(T))
    surova(k, M, [L, W, vk, R, sf, sr])
    kola(k, T)
    print(k, "vrcholů", len(M.V), "trojúhelníků", len(M.I), "materiálů", np.bincount(M.m).tolist())


def surova(jm, S, T):
    """Jednoduchý binární zápis pro auta_lod.mjs: počty, rozměry, polohy, normály, indexy, materiály trojúhelníků."""
    with open(OUT + jm + ".raw", "wb") as f:
        f.write(np.array([len(S.V), len(S.I)], np.uint32).tobytes() + np.array(T, np.float32).tobytes() + S.V.astype(np.float32).tobytes() + S.N.astype(np.float32).tobytes() + S.I.astype(np.uint32).tobytes() + S.m.astype(np.uint8).tobytes())


class Spara:
    """Úzká spára podél čáry: nejdřív rozříznout středem, pak na šířku (jinak by se mezi vrcholy sítě ztratila)."""

    def __init__(self, P):
        P = np.asarray(P, float)
        self.a, self.d = P[:-1], np.diff(P, axis=0)
        self.l2 = (self.d ** 2).sum(1)

    def __call__(self, x, y):
        o = np.empty(len(x))
        for i in range(0, len(x), 4000):
            p = np.c_[x[i:i + 4000], y[i:i + 4000]][:, None] - self.a[None]
            t = np.clip((p * self.d).sum(-1) / self.l2, 0, 1)
            q = p - self.d * t[..., None]
            D = (q ** 2).sum(-1)
            k = D.argmin(1)
            j = np.arange(len(k))
            o[i:i + 4000] = np.sqrt(D[j, k]) * np.where(self.d[k, 0] * p[j, k, 1] - self.d[k, 1] * p[j, k, 0] < 0, -1, 1)
        return o

    def vyrizni(self, M, u, v, kde, w=.0045, mat=2, jen=None):
        """u, v = souřadnice vrcholů v rovině čáry, kde = pole kladné tam, kde se spára smí kreslit."""
        M.rozdel(np.where(kde() > 0, self(u(), v()), 1.), None, jen)
        M.rozdel(np.minimum(w - np.abs(self(u(), v())), kde()), mat, jen)


def materialy(M, T):
    L, hw, R, sp, van, k = T["L"], T["W"] / 2, T["R"], T["spodek"], T.get("van"), T["k"]
    s = lambda: M.V[:, 0]
    y = lambda: M.V[:, 1]
    z = lambda: M.V[:, 2]
    N = lambda i: M.N[:, i]
    vnitr = lambda P: (lambda g: lambda a, b: -g(a, b))(Pole2(P, .008, .006))
    # plasty dole, podběhy, podvozek
    pl = .06 if T.get("plasty") else .0
    M.rozdel(sp + .065 + pl * 1.6 - y() + .02 * np.where(s() < .3, 1, 0), CERNA)
    M.rozdel(np.minimum(sp + .185 + pl - y(), s() - (L - .42)) if not van else np.minimum(.52 - y(), s() - (L - .30)), CERNA)
    if van:
        M.rozdel(np.minimum(.56 - y(), .45 - s()), CERNA)
    for c in (T["sf"], T["sr"]):
        r = np.hypot(s() - c, y() - R)
        if pl:
            M.rozdel(np.minimum(R + .042 + .062 - r, z() - .8 * hw), CERNA)
        r = np.hypot(s() - c, y() - R)
        M.rozdel(np.minimum(R + .047 - r, z() - (hw - .36)), PODBEH)
    M.rozdel(np.minimum(-N(1) - .8, sp + .05 - y()), PODBEH)
    # spáry: dveře, kapota, páté dveře
    dlo = krivka(T["dlo"])
    yb = lambda a: float(tab(T["belt"], a))
    a0, a1, b0 = T["dlo"][0][0] - .10, T["kap"] + (1.42 if not van else 1.33), T["dv2"]
    prah = sp + .115
    sB = a1
    dv = [[(a0 - .03, yb(a0) + .02), (a0 - .055, yb(a0) - .12), (a0 - .045, .55), (a0 + .01, prah + .05), (a0 + .07, prah), (sB - .06, prah), (sB - .01, prah + .05), (sB, .60), (sB - .005, yb(sB))]]
    if not van:
        rr = R + .11
        dv.append([(sB + .01, prah + .05), (sB + .06, prah), (T["sr"] - rr - .14, prah), (T["sr"] - rr - .06, prah + .06), (T["sr"] - rr * .80, R + rr * .62), (T["sr"] - .10, R + rr + .03), (b0 + .33, yb(b0) - .06), (b0 + .37, yb(b0) + .04)])
    else:
        dv.append([(sB + .04, prah + .02), (b0, prah + .02), (b0 + .03, prah + .05), (b0 + .03, 2.16), (b0, 2.20), (sB + .04, 2.20), (sB + .01, 2.16), (sB + .01, .5)])
        dv[0] = dv[0][:-1] + [(sB - .01, yb(sB)), (sB - .01, 1.93)]
    for P in dv:
        Spara(krivka(P)).vyrizni(M, s, y, lambda: (N(2) - .45) * .05, jen=[LAK])
    d = Spara(krivka([(T["kap"] - .02, hw * .80), (T["kap"] - .45, hw * .835), (.55, hw * .80), (.24, hw * .60), (.13, hw * .40), (.10, 0)])) if not van else Spara(krivka([(T["kap"] - .02, hw * .80), (.42, hw * .80), (.20, hw * .62), (.12, hw * .3), (.11, 0)]))
    d.vyrizni(M, s, z, lambda: np.minimum((N(1) - .30) * .05, T["kap"] - s()), jen=[LAK])
    # zadní víko: svislá spára
    zk = T["konc"]
    if van:
        M.rozdel(np.minimum(.005 - np.abs(z()), (N(0) - .5) * .05), CERNA, [LAK])
    d = Spara([(hw * (.70 if not van else .905), 2.3 if van else yb(L) + .02), (hw * (.735 if not van else .905), zk[1]), (hw * (.735 if not van else .905), sp + .33), (hw * .69, sp + .27), (0, sp + .27)])
    d.vyrizni(M, z, y, lambda: (N(0) - .35) * .05, jen=[LAK])
    # boční okna: černé lemování, sklo, sloupky
    g = shapely.Polygon(dlo).buffer(0)
    q = Pole2(np.array(g.buffer(.020).exterior.coords), 0, .006)
    M.rozdel(np.minimum(-q(s(), y()), (N(2) - .30) * .06), LESKC)
    q = Pole2(np.array(g.buffer(-.004).exterior.coords), .012, .006)
    M.rozdel(np.minimum(-q(s(), y()), (N(2) - .30) * .06), SKLO, [LESKC])
    sl = [(sB - .02, .045)] if not van else []
    if k in ("kombi", "mpv"):
        sl.append((b0 + .22, .030))
    elif k in ("hatch", "suv"):
        sl.append((b0 + .16, .018))
    elif k == "sedan":
        sl.append((b0 + .14, .014))
    sl.append((T["dlo"][0][0] + (.24 if not van else .0), .012 if not van else -.1))
    for a, w in sl:
        nk = .10 if a > sB + .3 else .0
        if w > 0:
            M.rozdel(np.minimum(w - np.abs(s() - a + nk * (y() - yb(a)) * 1.2), (N(2) - .25) * .06), LESKC, [SKLO])
    # čelní a zadní sklo
    y0, y1 = yb(T["kap"]) + (.052 if not van else .06), float(krivka(T["kab"])[:, 1].max()) - (.085 if not van else .28)
    zs = lambda a, b: a + (b - a) * np.clip((y() - y0) / (y1 - y0), 0, 1.2)
    w0, w1 = (hw * .80, hw * .635) if not van else (hw * .86, hw * .80)
    fr = lambda e: np.minimum(np.minimum(np.minimum(y1 - e - y(), y() - y0 - e * .4), zs(w0, w1) - e - z()), (-N(0) - .22) * .08)
    M.rozdel(fr(-.012), LESKC)
    M.rozdel(fr(.022), SKLO, [LESKC])
    (y0, y1), (w0, w1) = T["zad"], T["zadz"]
    zr = lambda e: np.minimum(np.minimum(np.minimum(y1 - e - y(), y() - y0 - e), zs(w0, w1) - e - z()), (N(0) - .20) * .08)
    M.rozdel(zr(-.012), LESKC)
    M.rozdel(zr(.016), SKLO, [LESKC])
    if van:
        M.rozdel(np.minimum(.035 - np.abs(z()), (N(0) - .3) * .05), LAK, [LESKC, SKLO])
    # přední světla: průhledný kryt, tmavý vnitřek, projektory a denní pásek
    ya, yo, zi, sl_ = T["svet"]
    hi = lambda: yo + .03 * np.clip(s() / sl_, 0, 1.4)
    lo = lambda: ya + .065 * np.clip(s() / sl_, 0, 1.4) ** 1.3
    la = lambda e: np.minimum(np.minimum(np.minimum(hi() - e - y(), y() - lo() - e), sl_ - e - s() + .10 * (y() - ya) / (yo - ya)), z() - zi - e - .10 * (yo - y()) / (yo - ya))
    M.rozdel(np.minimum(la(-.004), (.95 - np.abs(N(1))) * .1), CERNA, [LAK, CERNA])
    M.rozdel(np.minimum(la(.0025), (.95 - np.abs(N(1))) * .1), LAMPA, [CERNA])
    ym = (ya + yo) / 2 + .012
    for zc, r in ((zi + .135, .036), (zi + .245, .040)):
        M.rozdel(r - np.hypot(z() - zc, y() - ym - .012), SVET, [LAMPA])
    M.rozdel(np.minimum(lo() + .017 - y(), la(.004)), DRL, [LAMPA])
    # mřížka mezi světly a spodní nasávání
    if not van:
        M.rozdel(np.minimum(np.minimum(np.minimum(zi + .085 - .07 * (yo - y()) / (yo - ya) - z(), y() - ya + .025), yo - .006 - y()), (.22 - s()) * .2), MRIZ, [LAK, CERNA])
        M.rozdel(np.minimum(np.minimum(np.minimum(.60 - .5 * np.abs(y() - sp - .15) - z(), y() - sp - .07), sp + .225 - y()), (.30 - s()) * .2), MRIZ)
        M.rozdel(np.minimum(np.minimum(np.minimum(hw * .86 - z(), z() - .66), np.minimum(y() - sp - .10, sp + .25 - .25 * (z() - .66) - y())), (.40 - s()) * .2), CERNA, [LAK])
    else:
        M.rozdel(np.minimum(np.minimum(np.minimum(zi - .02 - z(), y() - .66), .86 - y()), (.25 - s()) * .2), MRIZ)
    # koncová světla
    y0, y1, zi, sl_ = zk
    u = lambda: L - s()
    if van:
        ko = lambda e: np.minimum(np.minimum(np.minimum(y1 - e - y(), y() - y0 - e), z() - zi - e), sl_ - u())
    else:
        ko = lambda e: np.minimum(np.minimum(np.minimum(y1 - e - y(), y() - y0 - e - .055 * np.clip(u() / sl_, 0, 1.2) ** 1.5), sl_ - e - u() + .12 * (y() - y0)), z() - zi - e - .35 * np.maximum(y0 + .06 - y(), 0))
    M.rozdel(np.minimum(ko(-.004), (.92 - np.abs(N(1))) * .1), CERNA, [LAK, LESKC])
    M.rozdel(np.minimum(ko(.0025), (.92 - np.abs(N(1))) * .1), KONC, [CERNA])
    yc = y0 + (y1 - y0) * (.36 if not van else .30)
    M.rozdel(np.minimum(np.minimum(.018 - np.abs(y() - yc - .02), zi + .16 - z()), ko(.012)), KONCB, [KONC])
    # odrazky, sklíčko zrcátka
    M.rozdel(np.minimum(np.minimum(.012 - np.abs(y() - sp - .215 - pl), .05 - np.abs(z() - hw * .66)), (N(0) - .3) * .05), KONC, [LAK, CERNA])
    zm, ym, sm = hw * (.985 if not van else 1.) + .052, T["dlo"][0][1] + (.085 if not van else .17), T["dlo"][0][0] + (.10 if not van else .06)
    e = np.maximum(np.abs(z() - zm) / (.088 if not van else .07), np.abs(y() - ym) / (.058 if not van else .13))
    M.rozdel(np.minimum((1 - e) * .05, np.minimum((N(0) - .55) * .05, s() - sm)), CHROM)
    M.rozdel(np.minimum(np.minimum(np.minimum(ym - (.052 if not van else .13) - y(), y() - ym + (.085 if not van else .17)), z() - hw * .955), .06 - np.abs(s() - sm)), CERNA, [LAK])


# --- drobné díly --------------------------------------------------------------------------------------------------------------
def kvadr(c, d, m, zk=.0):
    """Kvádr se zkosenými hranami (x, y, z = střed, rozměry)."""
    c, d = np.asarray(c, float), np.asarray(d, float) / 2
    V, N, I = [], [], []
    for a in range(3):
        for sg in (-1, 1):
            n = np.zeros(3)
            n[a] = sg
            u, v = np.eye(3)[(a + 1) % 3], np.eye(3)[(a + 2) % 3]
            o = len(V)
            for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                V.append(c + n * d + u * p * (d[(a + 1) % 3] - zk) + v * q * (d[(a + 2) % 3] - zk))
                w = n + .35 * (u * p + v * q) if zk else n
                N.append(w / np.linalg.norm(w))
            I += [(o, o + 1, o + 2), (o, o + 2, o + 3)] if sg > 0 else [(o, o + 2, o + 1), (o, o + 3, o + 2)]
    return Sit(V, N, I, m)


def trubka(P, r, m, n=7):
    P = np.asarray(P, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    V, N, I = [], [], []
    for p, t in zip(P, T):
        a = np.cross(t, [0, 1, 0] if abs(t[1]) < .9 else [1, 0, 0])
        a /= np.linalg.norm(a)
        b = np.cross(a, t)
        for j in range(n):
            w = np.cos(2 * np.pi * j / n) * a + np.sin(2 * np.pi * j / n) * b
            V.append(p + w * r)
            N.append(w)
    for i in range(len(P) - 1):
        for j in range(n):
            a, b, c, d = i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j
            I += [(a, b, c), (a, c, d)]
    S = Sit(V, N, I, m)
    q = np.cross(S.V[S.I[:, 1]] - S.V[S.I[:, 0]], S.V[S.I[:, 2]] - S.V[S.I[:, 0]])
    if (q * S.N[S.I[:, 0]]).sum() < 0:
        S.I = S.I[:, [0, 2, 1]]
    return S


def doplnky(T):
    """Jednou na každé straně (z > 0): kliky, střešní ližiny."""
    L, hw, van = T["L"], T["W"] / 2, T.get("van")
    X = lambda s: L / 2 - s
    sB = T["kap"] + (1.42 if not van else 1.33)
    yk = float(tab(T["belt"], sB)) - (.125 if not van else .20)
    S = kvadr([X(sB - .17), yk, hw * .992 + .010], [.19, .026, .030], LAK, .007)
    if not van:
        S.pridej(kvadr([X(T["dv2"] + .10), yk + .02, hw * .985 + .010], [.19, .026, .030], LAK, .007))
    if "ližiny" in T:
        a, b = T["ližiny"]
        ks = krivka(T["kab"])
        s = np.linspace(a, b, 12)
        yy = np.interp(s, ks[:, 0], ks[:, 1])
        zz = hw * .655
        dv = np.minimum(1, np.minimum(s - a, b - s) / .10)
        S.pridej(trubka(np.c_[X(s), yy - .062 + .055 * dv, np.full(12, zz)], .013, LESKC, 6))
    return S


FONT = {"0": "111101101101111", "B": "110101110101110", "2": "111001111100111", "6": "111100111101111"}


def stred(T):
    """Díly v ose auta: SPZ, stěrače, anténa, výfuk."""
    L, hw, van = T["L"], T["W"] / 2, T.get("van")
    X = lambda s: L / 2 - s
    S = None
    ya = T["svet"][0]
    for x, y, sm in ((X(.0) + .006, ya - .115 if not van else .50, 1), (X(L) - (.0 if not van else -.004) - .000 + (.012 if not van else 0), T["konc"][0] - .055 if not van else .78, -1)):
        d = kvadr([x, y, 0], [.012, .112, .52], SPZ, .002)
        S = d if S is None else (S.pridej(d) or S)
        S.pridej(kvadr([x + .0068 * sm, y, .238 * sm], [.003, .104, .038], SPZM))
        V, N, I = [], [], []
        for i, zn in enumerate("0B0 2026"):                  # nula na začátku: taková značka v Česku nevzniká
            for a in range(5):
                for b in range(3):
                    if FONT.get(zn, "000000000000000")[a * 3 + b] == "1":
                        zz, yy = -(-.182 + i * .0535 + (b - 1) * .0125) * sm, y + (2 - a) * .0142
                        o = len(V)
                        for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                            V.append([x + .0068 * sm, yy + v * .0072, zz + u * .0063 * -sm])
                            N.append([sm, 0, 0])
                        I += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
        S.pridej(Sit(V, N, I, SPZT))
    if not van:
        kab = krivka(T["kab"])
        i = np.argmin(np.abs(kab[:, 0] - (T["zad"][1] and L - (.95 if T["k"] == "sedan" else .55))))
        S.pridej(kvadr([X(kab[i, 0] - .12), kab[i, 1] + .012, 0], [.10, .040, .030], LAK, .013))
        for z in (.42, -.10):                                # stěrače
            y0 = float(tab(T["belt"], T["kap"])) + .048
            S.pridej(trubka([[X(T["kap"] + .03), y0, z], [X(T["kap"] + .085), y0 + .035, z - .25], [X(T["kap"] + .115), y0 + .055, z - .48]], .008, CERNA, 5))
        if T["k"] != "suv":
            S.pridej(trubka([[X(L - .34), T["spodek"] + .052, -.50], [X(L - .085), T["spodek"] + .056, -.50]], .026, CHROM, 8))
    return S


def rotace(prof, m, n):
    """Rotační těleso kolem osy z: prof = [(r, z)], normály hladké."""
    P = np.asarray(prof, float)
    t = np.gradient(P, axis=0)
    nn = np.c_[t[:, 1], -t[:, 0]]
    nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    a = np.arange(n + 1) * 2 * np.pi / n
    V = np.stack([np.outer(P[:, 0], np.cos(a)), np.outer(P[:, 0], np.sin(a)), np.repeat(P[:, 1:2], n + 1, 1)], -1).reshape(-1, 3)
    N = np.stack([np.outer(nn[:, 0], np.cos(a)), np.outer(nn[:, 0], np.sin(a)), np.repeat(nn[:, 1:2], n + 1, 1)], -1).reshape(-1, 3)
    I = []
    for i in range(len(P) - 1):
        for j in range(n):
            p, q = i * (n + 1) + j, (i + 1) * (n + 1) + j
            I += [(p, p + 1, q + 1), (p, q + 1, q)]
    S = Sit(V, N, I, m)
    q = np.cross(S.V[S.I[:, 1]] - S.V[S.I[:, 0]], S.V[S.I[:, 2]] - S.V[S.I[:, 0]])
    if (q * S.N[S.I[:, 0]]).sum() < 0:
        S.I = S.I[:, [0, 2, 1]]
    return S


def kolo(R, druh, n=36):
    """Kolo s vnější stranou v +z: pneumatika, ráfek s paprsky, kotouč."""
    b, Rr = .10, R * .665
    S = rotace([(Rr - .012, b * .80), (Rr + .006, b * .97), (Rr + .03, b * 1.04), ((R + Rr) / 2, b * 1.07), (R - .028, b * .99), (R - .010, b * .86), (R - .002, b * .62), (R, b * .3), (R, -b * .5), (R - .012, -b * .85), (Rr, -b * .9)], GUMA, n)
    S.pridej(rotace([(Rr - .012, b * .80), (Rr - .020, b * .86), (Rr - .030, b * .78), (Rr - .036, b * .2), (Rr - .040, -b * .5)], RAFEK, n))
    S.pridej(rotace([(Rr * .80, -b * .02), (Rr * .80, b * .06), (Rr * .30, b * .06)], KOTOUC, 20))
    S.pridej(rotace([(Rr - .03, -b * .45), (0.001, -b * .45)], PODBEH, 12))
    pap = {0: (5, .115, .30), 1: (10, .052, .12), 2: (7, .075, .16)}[druh]
    for i in range(pap[0]):
        a = 2 * np.pi * i / pap[0]
        for j in ((-1, 1) if druh == 0 else (0,)):
            u0, u1 = a + j * .16, a + j * pap[2] * .75
            p0, p1 = np.array([np.cos(u0), np.sin(u0)]) * Rr * .22, np.array([np.cos(u1), np.sin(u1)]) * (Rr - .028)
            t = (p1 - p0) / np.linalg.norm(p1 - p0)
            q = np.array([-t[1], t[0]])
            w0, w1 = Rr * pap[1] * (1.0 if druh else .62), Rr * pap[1] * (.85 if druh else .50)
            zz = lambda r: b * (.80 - .22 * np.sin(np.clip(r, 0, 1) * np.pi) * .6 + .02)
            K = []
            for r in (0, .35, .7, 1.):
                c, w = p0 + (p1 - p0) * r, w0 + (w1 - w0) * r
                z1 = zz(r) if r < 1 else b * .80
                K.append([np.r_[c - q * w * 1.25, z1 - .032], np.r_[c - q * w, z1], np.r_[c + q * w, z1], np.r_[c + q * w * 1.25, z1 - .032]])
            V, N, I = [], [], []
            for r in range(3):
                for h, nn in ((0, np.r_[-q, .5]), (1, np.r_[0, 0, 1.]), (2, np.r_[q, .5])):
                    o = len(V)
                    V += [K[r][h], K[r + 1][h], K[r + 1][h + 1], K[r][h + 1]]
                    N += [nn / np.linalg.norm(nn)] * 4
                    I += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
            s_ = Sit(V, N, I, RAFEK)
            c_ = np.cross(s_.V[s_.I[:, 1]] - s_.V[s_.I[:, 0]], s_.V[s_.I[:, 2]] - s_.V[s_.I[:, 0]])
            f_ = (c_ * s_.N[s_.I[:, 0]]).sum(1) < 0
            s_.I[f_] = s_.I[f_][:, [0, 2, 1]]
            S.pridej(s_)
    S.pridej(rotace([(Rr * .27, b * .60), (Rr * .255, b * .80), (Rr * .10, b * .84), (0.001, b * .84)], RAFEK, 16))
    S.pridej(rotace([(Rr * .10, b * .845), (0.001, b * .86)], CERNA, 10))
    return S


def kola(k, T):
    d = {"hatch": 1, "sedan": 0, "kombi": 2, "suv": 0, "mpv": 1, "van": 1}[k]
    for n, seg in (("k", 32), ("k1", 14)):
        S = kolo(T["R"], d, seg)
        surova("%s_%s" % (k, n), S, [0] * 6)


if __name__ == "__main__":
    for k in sys.argv[1:] or ("hatch", "kombi", "sedan", "suv", "mpv", "van"):
        postav(k)
