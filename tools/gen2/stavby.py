"""Stavby podle zaměření a fotografií: mosty, lávky, tunely, portály, stanice, oblouky trolejí, zdi, ploty, zábradlí.

Výstup: web/data/stavby.json (seznam buněk, cedule), s_I_J.txt po blocích 2×2 buněk, stavby_hrube.bin (zdálky viditelné části).
"""
import base64
import gzip
import json
import os
import pickle
import sys
from collections import defaultdict

import cv2
import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))

from exp_povrch import sklad  # noqa: E402
from plochy import cary
import brany
import trolejove_vedeni
from spolecne import mosty3d, DATA, OUT, X0, X1, Z0, Z1, nacti, scena, uloz, vystup
from stavitel import Stavitel, zabal

W = "/home/claude/barrandov/web/data/"
H = np.load(OUT + "vyska.npy", mmap_mode="r")
G = Stavitel()
CEDULE = []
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


def zem(x, z):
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


# --- mosty ---------------------------------------------------------------------------
MOSTY_PESI = {1000163, 1000172, 1000175, 1000170, 1000131}


def mosty():
    B = defaultdict(list)
    kolej = set()
    for i, a, p, q in mosty3d():
        B[a["ID_BUD"]].append((p, q))
        if a.get("DRUH") == "rail":
            kolej.add(a["ID_BUD"])
    tr = [s for s in vystup("plochy.pkl") if s[0] in ("trat",)]
    pocet = 0
    for k, F in B.items():
        c = np.concatenate([p for p, _ in F])
        if not (X0 + 3 < c[:, 0].min() and c[:, 0].max() < X1 - 3 and Z0 + 3 < c[:, 2].min() and c[:, 2].max() < Z1 - 3):
            continue
        pocet += 1
        pesi = k in MOSTY_PESI or 1200000 <= k < 1300000 or np.ptp(c[:, 0]) * np.ptp(c[:, 2]) < 900 and np.ptp(c[:, 1]) > .5 and False
        for p, q in F:
            for a, b in zip(q, q[1:] + [len(p)]):
                r = p[a:b]
                if len(r) > 1 and np.allclose(r[0], r[-1], atol=.002):
                    r = r[:-1]
                if len(r) < 3:
                    continue
                n = np.zeros(3)
                for i in range(len(r)):                  # Newellova normála
                    u, v = r[i], r[(i + 1) % len(r)]
                    n += [(u[1] - v[1]) * (u[2] + v[2]), (u[2] - v[2]) * (u[0] + v[0]), (u[0] - v[0]) * (u[1] + v[1])]
                l = np.linalg.norm(n)
                if l < .02:
                    continue
                n /= l
                if abs(n[1]) > .35:                      # mostovka nebo spodek
                    pl = Polygon(r[:, [0, 2]]).buffer(0)
                    if pl.is_empty:
                        continue
                    M = np.linalg.lstsq(np.c_[r[:, 0], r[:, 2], np.ones(len(r))], r[:, 1], rcond=None)[0]
                    f = lambda x, z, M=M: M[0] * x + M[1] * z + M[2]
                    # vršek: je v okolí jiná plocha níž?
                    ys = r[:, 1].mean()
                    m = pl.representative_point()
                    vrch = not any(abs(u[1]) > .35 and w_.contains(m) and h_ > ys + .15 for u, w_, h_ in STR.get(k, []))
                    STR.setdefault(k, []).append((n, pl, ys))
                    if vrch:
                        MOSTOVKA.append((k, pl, f))
                        pochozi(pl, f)
                        G.b((150, 146, 138) if pesi else (118, 116, 112), "dlazba" if pesi else "sterk" if k in kolej else "asfalt").deska(pl, lambda x, z, f=f: f(x, z) + .02)
                    G.b((158, 155, 148), "beton")
                    a_ = shapely.get_parts(shapely.constrained_delaunay_triangles(pl))
                    t_ = shapely.get_coordinates(a_).reshape(-1, 4, 2)[:, :3]
                    ar = (t_[:, 1, 0] - t_[:, 0, 0]) * (t_[:, 2, 1] - t_[:, 0, 1]) - (t_[:, 2, 0] - t_[:, 0, 0]) * (t_[:, 1, 1] - t_[:, 0, 1])
                    t_[ar < 0] = t_[ar < 0][:, ::-1]
                    V = t_.reshape(-1, 2)
                    G.pridej(np.c_[V[:, 0], f(V[:, 0], V[:, 1]) - (.03 if vrch else 0), V[:, 1]], V, [0, -1, 0], np.arange(len(V)).reshape(-1, 3))
                else:                                    # svislá stěna: oboustranně
                    e = r[1] - r[0]
                    G.b((172, 169, 162), "beton")
                    ex = np.array([-n[2], 0, n[0]]) if np.hypot(n[0], n[2]) > 1e-6 else np.array([1., 0, 0])
                    ex /= np.linalg.norm(ex)
                    U = np.c_[r @ ex, r[:, 1]]
                    pl = Polygon(U)
                    if not pl.is_valid or pl.area < .01:
                        continue
                    t_ = shapely.get_coordinates(shapely.get_parts(shapely.constrained_delaunay_triangles(pl))).reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
                    c0 = float((r @ np.array([n[0], 0, n[2]])).mean() / (n[0] ** 2 + n[2] ** 2))
                    V = np.c_[ex[0] * t_[:, 0] + n[0] * c0, t_[:, 1], ex[2] * t_[:, 0] + n[2] * c0]
                    I = np.arange(len(V)).reshape(-1, 3)
                    o = (np.cross(V[1] - V[0], V[2] - V[0]) @ n) > 0
                    G.pridej(V, np.c_[t_[:, 0], -t_[:, 1]], n, I if o else I[:, ::-1])
        vrsky = [q for q in MOSTOVKA if q[0] == k]
        if vrsky:
            zabradli_mostu(k, vrsky)
    print("mosty", pocet)


STR = {}
MOSTOVKA = []


def zabradli_mostu(k, V):
    """Zábradlí po volných okrajích mostovky; kde navazuje chodník nebo silnice, okraj zůstane volný."""
    U = shapely.union_all([p.buffer(.03) for _, p, _ in V]).buffer(-.03)
    st = STRtree([p for _, p, _ in V])

    def vy(x, z):
        j = st.nearest(shapely.points(x, z))
        return np.array([V[a][2](u, w) for a, u, w in zip(np.atleast_1d(j), np.atleast_1d(x), np.atleast_1d(z))])
    pesi = k in MOSTY_PESI
    for g in shapely.get_parts(U):
        if g.geom_type != "Polygon" or g.area < 6:
            continue
        for h in [g.exterior, *g.interiors]:
            c = shapely.get_coordinates(shapely.segmentize(h, 1.))
            m = (c[:-1] + c[1:]) / 2
            d = np.diff(c, axis=0)
            n = np.c_[d[:, 1], -d[:, 0]] / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
            n *= -np.where(shapely.contains_xy(g, *(m + n * .1).T), 1, -1)[:, None]
            volno = vy(*m.T) - zem(*(m + n * .9).T) > .55
            for a, b, v in useky(volno):
                if not v or b - a < 2:
                    continue
                Q = c[a:b + 1] - np.r_[n[a:b], n[b - 1:b]] * (.10 if pesi else .16)
                if k == 1000198:                         # hlubočepský most: betonový parapet s červeným madlem
                    Y = vy(*Q.T)
                    zed(Q, Y - .1, Y + .92, .22, (196, 192, 182), "beton", rimsa=True)
                    G.b((168, 40, 34), "kov").trubka(np.c_[Q[:, 0], Y + 1.18, Q[:, 1]], .035, 7)
                    continue
                with zblizka():
                    if k == 1000170:                     # zakřivená lávka: bílé ohnuté sloupky a vodorovné trubky
                        l = LineString(Q)
                        s = np.linspace(0, l.length, max(2, int(l.length / 1.9) + 1))
                        R = shapely.get_coordinates(shapely.line_interpolate_point(l, s))
                        Y = vy(*R.T)
                        for q, y in zip(R, Y):
                            G.b((226, 228, 228), "kov").trubka([[q[0], y - .25, q[1]], [q[0], y + .6, q[1]], [q[0], y + 1.15, q[1]]], .04, 7)
                        for hh, rr in ((1.16, .035), (.95, .014), (.74, .014), (.53, .014), (.32, .014), (.12, .014)):
                            G.trubka(np.c_[R[:, 0], Y + hh, R[:, 1]], rr, 6)
                    else:
                        plot(Q, 1.1, "tyce", (128, 140, 148) if pesi else (112, 124, 134), y=lambda x, z: vy(x, z))
                        Y = vy(*Q.T)
                        G.b((136, 146, 152), "kov").trubka(np.c_[Q[:, 0], Y + 1.12, Q[:, 1]], .035, 7)


def lavka(osy, sirka, y, zabr=(150, 154, 156), sloupy=()):
    """Zábradlí lávky po obou stranách: osa [(x, z)…], y(x, z) výška mostovky."""
    P = shapely.get_coordinates(shapely.segmentize(LineString(osy), 2.))
    d = np.gradient(P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    n = np.c_[-d[:, 1], d[:, 0]]
    for s in (-1, 1):
        Q = P + n * s * (sirka / 2 - .06)
        plot(Q, 1.1, "tyce", zabr, y=y, sloupky=True)
        Y = y(Q[:, 0], Q[:, 1])
        G.b(zabr, "kov").trubka(np.c_[Q[:, 0], Y + 1.12, Q[:, 1]], .032, 7)


# --- trať ----------------------------------------------------------------------------
def tunely(T):
    """Tubus z trámových stropů a betonových stěn, portály."""
    L, _ = cary({76430: ""})
    L = shapely.get_parts(shapely.line_merge(shapely.union_all(L, grid_size=.01)))
    t = STRtree(L)
    from koleje import PORTALY
    Tn = []
    for s0, s1, *_ in PORTALY:
        s = np.arange(s0 - 2, s1 + 2.01, 2.)
        ep, el = [], []
        for v in s:                                      # vzdálenost stěn od koleje A
            p, nn = T.bod(v, 0.)[[0, 2]], [np.interp(v, T.s, T.n[:, 0]), np.interp(v, T.s, T.n[:, 1])]
            eb = float(np.interp(v, T.s, T.eb))
            r = LineString([p + np.array(nn) * 1.2, p + np.array(nn) * 9])
            l = LineString([p + np.array(nn) * (eb - 1.2), p + np.array(nn) * (eb - 9)])
            q = [g.distance(Point(p)) for j in t.query(r, predicate="intersects") for g in [shapely.intersection(L[j], r)]]
            ep.append(min(q) if q else np.nan)
            q = [g.distance(Point(p)) for j in t.query(l, predicate="intersects") for g in [shapely.intersection(L[j], l)]]
            el.append(-min(q) if q else np.nan)
        ep, el = np.array(ep), np.array(el)
        eb = np.interp(s, T.s, T.eb)
        ep = np.where(np.isfinite(ep), ep, np.nanmedian(ep) if np.isfinite(ep).any() else 2.6)
        el = np.where(np.isfinite(el), el, eb - (np.nanmedian(eb - el) if np.isfinite(el).any() else 2.6))
        ep, el = gaussian_filter1d(np.clip(ep, 2.1, 6), 2, mode="nearest"), gaussian_filter1d(np.minimum(el, eb - 2.1), 2, mode="nearest")
        Tn.append((s0, s1, s, ep, el))
        O, n = T.bod(s, 0.), np.c_[np.interp(s, T.s, T.n[:, 0]), np.interp(s, T.s, T.n[:, 1])]
        q = lambda e, h: np.c_[O[:, 0] + n[:, 0] * e, O[:, 1] + h, O[:, 2] + n[:, 1] * e]
        vy = 5.35
        G.b((112, 110, 104), "beton")
        G.ctyrky(q(ep, -.35)[:-1], q(ep, -.35)[1:], q(ep, vy)[1:], q(ep, vy)[:-1])
        for u in (ep, el):
            prekazka(q(u, 0)[:, [0, 2]], O[:, 1] - 1, O[:, 1] + vy)
        G.ctyrky(q(el, -.35)[1:], q(el, -.35)[:-1], q(el, vy)[:-1], q(el, vy)[1:])
        G.b((92, 88, 82), "beton").ctyrky(q(el, vy)[:-1], q(ep, vy)[:-1], q(ep, vy)[1:], q(el, vy)[1:])
        G.b((255, 255, 255), "sterk").ctyrky(q(el, -.215)[1:], q(ep, -.215)[1:], q(ep, -.215)[:-1], q(el, -.215)[:-1])
        # chodníčky, trámy stropu, světla, kabelové lávky
        for e, sm in ((ep, -1), (el, 1)):
            G.b((128, 125, 118), "beton")
            G.ctyrky(*(q(e + sm * (.75 if u else 0), .12)[v_] for u, v_ in (((0, slice(1, None)), (1, slice(1, None)), (1, slice(None, -1)), (0, slice(None, -1))) if sm < 0 else ((1, slice(1, None)), (0, slice(1, None)), (0, slice(None, -1)), (1, slice(None, -1))))))
            A_, B_ = q(e + sm * .75, -.2), q(e + sm * .75, .12)
            G.ctyrky(*((A_[1:], A_[:-1], B_[:-1], B_[1:]) if sm < 0 else (A_[:-1], A_[1:], B_[1:], B_[:-1])))
            G.b((60, 62, 64), "kov").trubka(q(e + sm * .09, 3.1), .045, 6)
            G.trubka(q(e + sm * .09, 2.95), .03, 6)
        for v in np.arange(s0 + 1, s1 - 1, 2.4):
            a_, b_ = float(np.interp(v, s, el)), float(np.interp(v, s, ep))
            c = T.bod(v, (a_ + b_) / 2, vy - .42)
            nn = [np.interp(v, T.s, T.n[:, 0]), np.interp(v, T.s, T.n[:, 1])]
            G.b((78, 66, 56), "kov").kvadr(c, nn, b_ - a_, .42, .26, dno=True)
        for v in np.arange(s0 + 4, s1 - 3, 9.):
            for e, sm in ((ep, -1), (el, 1)):
                c = T.bod(v, float(np.interp(v, s, e)) + sm * .12, 3.75)
                tt = [np.interp(v, T.s, T.t[:, 0]), np.interp(v, T.s, T.t[:, 1])]
                G.b((255, 244, 222), "svitidlo").kvadr(c, tt, 1.3, .12, .14, dno=True)
        # vnější portál: čelo nad otvorem a po stranách
        for v, sm in ((s0, -1), (s1, 1)):
            nn = np.array([np.interp(v, T.s, T.n[:, 0]), np.interp(v, T.s, T.n[:, 1])])
            a_, b_ = float(np.interp(v, s, el)), float(np.interp(v, s, ep))
            ex = nn * -sm
            c = T.bod(v, (a_ + b_) / 2, 0)
            hor = max(5.9, float(max(zem(*(c[[0, 2]] - np.array([np.interp(v, T.s, T.t[:, 0]), np.interp(v, T.s, T.t[:, 1])]) * sm * 3 + nn * u)) for u in (-3, 0, 3)) + .5 - c[1]))
            G.b((214, 212, 204), "panel")
            for x_, w_, h0, h1 in ((0, b_ - a_ + .1, vy - .5, hor), (-(b_ - a_) / 2 - .45, .9, -.4, hor), ((b_ - a_) / 2 + .45, .9, -.4, hor)):
                q0 = c + np.array([nn[0], 0, nn[1]]) * x_
                G.kvadr(q0 + [0, h0, 0], nn, w_, h1 - h0, .5, dno=True)
            tn = np.array([np.interp(v, T.s, T.t[:, 0]), np.interp(v, T.s, T.t[:, 1])])
            G.kvadr(c + np.array([-tn[0] * sm * 1.6, hor - .3, -tn[1] * sm * 1.6]), nn, b_ - a_ + 1.8, .28, 3.4, dno=True)
            R = np.array([c[[0, 2]] + nn * u for u in np.linspace(-(b_ - a_) / 2 - .9, (b_ - a_) / 2 + .9, 7)])
            zabradli_trubky(R, 1.05, (120, 126, 128), 2., 2, y=lambda x, z, v=c[1] + hor: np.full(len(x), v))
    return Tn


def tunel_osa(T, s0, s1, s, ep, el):
    """Přímka tunelu pro výpočet šera: konce, výšky, střed a poloviční šířka."""
    a, b = T.bod(s0, 0.), T.bod(s1, 0.)
    d = (b - a)[[0, 2]]
    d /= np.linalg.norm(d)
    n = np.array([-d[1], d[0]])
    Q = [(T.bod(v, e)[[0, 2]] - a[[0, 2]]) @ n for v, p, l in zip(s, ep, el) for e in (p, l)]
    return [round(float(x), 2) for x in (a[0], a[2], b[0], b[2], a[1], b[1], (max(Q) + min(Q)) / 2, (max(Q) - min(Q)) / 2 + .1)]


def vlakove_koleje():
    """Kolejnice a pražce železnice; na mostech leží na mostovce."""
    import zeleznice
    st = STRtree([p for _, p, _ in MOSTOVKA])

    def mostovka(x, z):
        v = np.full(len(x), np.nan)
        i, j = st.query(shapely.points(x, z), predicate="within")
        for a, b in zip(i, j):
            v[a] = MOSTOVKA[b][2](x[a], z[a])
        return v
    with zblizka():
        O = zeleznice.osy(zem, mostovka)
        pr = zeleznice.poloz(G, O)
    print("železnice: kolejí", len(O), "%.1f km" % (sum(len(o[0]) for o in O) * zeleznice.KROK / 1000), "pražců", len(pr))
    return pr


def koleje(T):
    """Kolejnice a pražce pro všechny koleje; pražce jen ve štěrku a na mostech."""
    with zblizka():
        from koleje import typ_v
        A = T.o["A"]
        ta = cKDTree(A["P"])
        hot = None
        PR = []
        for k in ("A", "B", "LS", "LB"):
            o = T.o[k]
            s = np.arange(0, o["s"][-1], 1.)
            P = np.c_[np.interp(s, o["s"], o["P"][:, 0]), np.interp(s, o["s"], o["P"][:, 1])]
            y = np.interp(s, o["s"], o["y"]) + .10
            t = np.gradient(P, axis=0)
            t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
            n = np.c_[-t[:, 1], t[:, 0]]
            typ = np.array([str(x) for x in o["t"]])[np.clip(np.searchsorted(o["s"], s), 0, len(o["s"]) - 1)]
            sa = A["s"][ta.query(P)[1]]
            pov = np.array(["sterk" if tt != "." else typ_v(v, k) for tt, v in zip(typ, s)])
            S = np.c_[P[:, 0], y, P[:, 1]]
            ote = np.isin(pov, ["sterk"])
            for e in (.7535, -.7535):
                for od, do, st in useky(ote):
                    do = min(do + 1, len(s))
                    if do - od < 2:
                        continue
                    G.b((150, 150, 150), "kov")
                    G.tazeni(S[od:do], n[od:do], [(e - .036, -.012), (e - .030, 0), (e + .030, 0), (e + .036, -.012)])
                    G.b((92, 70, 56), "hladka")
                    G.tazeni(S[od:do], n[od:do], [(e - .075, -.17), (e - .070, -.155), (e - .010, -.13), (e - .010, -.045), (e - .036, -.035), (e - .036, -.012)])
                    G.tazeni(S[od:do], n[od:do], [(e + .036, -.012), (e + .036, -.035), (e + .010, -.045), (e + .010, -.13), (e + .070, -.155), (e + .075, -.17)])
                    if not st:                               # žlábek v zapuštěné koleji
                        G.b((38, 36, 34), "hladka")
                        g = -1 if e > 0 else 1
                        a, b = sorted((e + g * .036, e + g * .085))
                        G.tazeni(S[od:do], n[od:do], [(a, -.004), (b, -.004)])
            # pražce
            ss = np.arange(.3, o["s"][-1] - .3, .61)
            i = np.clip(np.round(ss).astype(int), 0, len(s) - 1)
            ok = ote[i]
            if hot is not None and k in ("LS", "LB"):
                ok &= hot.query(P[i])[0] > 1.6
            hot = cKDTree(P) if hot is None else cKDTree(np.vstack([hot.data, P]))
            X = np.c_[np.interp(ss, s, P[:, 0]), np.interp(ss, s, y), np.interp(ss, s, P[:, 1]), np.arctan2(n[i, 0], n[i, 1])]
            PR.append(X[ok])
        return np.concatenate(PR)


def useky(b):
    """Souvislé úseky stejné hodnoty: od, do, hodnota."""
    z = np.r_[0, np.flatnonzero(np.diff(np.asarray(b, int))) + 1, len(b)]
    return [(a, c, bool(b[a])) for a, c in zip(z[:-1], z[1:])]


def troleje(T, Tn):
    """Oblouky a stožáry na zaměřených místech, trolejové dráty."""
    S = []
    for f in nacti("dtm/body.pkl"):
        k = f["attributes"]["CTMTP_KOD"]
        if k in (26015, 26010, 76010):                  # druhá pata oblouku bývá vedená jako obyčejný sloup
            g = f["geometry"]
            p = scena([[g["x"], g["y"]]])[0]
            if X0 < p[0] < X1 and Z0 < p[1] < Z1:
                s, e, d = T.stan(p)
                eb = float(np.interp(s, T.s, T.eb))
                if d < 11 and eb - 8.5 < e < 8.5:
                    S.append((s, e, p[0], p[1], k == 26015))
    S = np.array(sorted(S))
    print("trakčních stožárů u trati", len(S))
    pouz = np.zeros(len(S), bool)
    obl, stoz = [], []
    for i in range(len(S)):
        if pouz[i]:
            continue
        eb = float(np.interp(S[i, 0], T.s, T.eb))
        ven = S[i, 1] > .9 or S[i, 1] < eb - .9
        if not S[i, 4] and not any(S[j, 4] and abs(S[j, 0] - S[i, 0]) < 3.2 for j in range(max(0, i - 6), min(len(S), i + 7))):
            pouz[i] = True
            continue
        j = [j for j in range(len(S)) if j != i and not pouz[j] and abs(S[j, 0] - S[i, 0]) < 3.2 and (S[j, 1] - eb / 2) * (S[i, 1] - eb / 2) < 0 and 6 < abs(S[j, 1] - S[i, 1]) < 17] if ven else []
        if j and S[i, 0] > 1430:
            j = j[0]
            pouz[i] = pouz[j] = True
            obl.append((S[i], S[j]))
        else:
            pouz[i] = True
            if S[i, 4]:
                stoz.append(S[i])
    sed = (134, 138, 142)
    for a, b in obl:
        a, b = (a, b) if a[1] < b[1] else (b, a)
        p, q = np.array([a[2], a[3]]), np.array([b[2], b[3]])
        sp = np.linalg.norm(q - p)
        m = (p + q) / 2
        ex = (q - p) / sp
        y = float(T.bod((a[0] + b[0]) / 2, 0.)[1])
        R = sp / 2 * 1.06
        hc = np.sqrt(R * R - (sp / 2) ** 2)
        dy = max(0, 7.3 - (hc + R))
        w = np.linspace(-np.pi / 2 - np.arccos(np.clip((sp / 2) / R, -1, 1)) * 0 - np.pi / 2 * .0, 0, 2)
        f0 = np.arcsin(-hc / R)
        th = np.linspace(np.pi - f0, f0, 33)
        P = np.c_[m[0] + ex[0] * R * np.cos(th), y - .25 + dy + hc + R * np.sin(th), m[1] + ex[1] * R * np.cos(th)]
        if dy > 0:
            P = np.vstack([[P[0, 0], y - .5, P[0, 2]], P, [P[-1, 0], y - .5, P[-1, 2]]])
        G.b(sed, "kov").trubka(P, .115, 10)
        for u in (p, q):
            G.b((150, 147, 140), "beton").kvadr([u[0], y - .4, u[1]], ex, .5, .55, .5)
        # svítidlo ve vrcholu a příčné lano
        G.b((90, 94, 98), "kov").kvadr([m[0], y + dy + hc + R - .62, m[1]], ex, .34, .2, .34, dno=True)
        x = np.sqrt(max(R * R - (6.35 - dy - hc) ** 2, .5))
        G.b((52, 50, 48), "kov").trubka([[m[0] - ex[0] * x, y + 6.35, m[1] - ex[1] * x], [m[0], y + 6.15, m[1]], [m[0] + ex[0] * x, y + 6.35, m[1] + ex[1] * x]], .012, 4)
    for s, e, x, z, _ in stoz:
        y = float(T.bod(s, 0.)[1])
        eb = float(np.interp(s, T.s, T.eb))
        v = 7.6
        G.b((112, 116, 118) if s > 1430 else (84, 90, 96), "kov").trubka([[x, y - .4, z], [x, y + v * .5, z], [x, y + v, z]], .11, 9)
        cile = [0., eb] if eb - 1 < e < 1 else ([0., eb] if e > 0 else [eb, 0.])
        G.b((96, 100, 104), "kov")
        for c in cile[:2]:
            if abs(c - e) > 9.5:
                continue
            q = T.bod(s, c + np.sign(e - c) * .0, 6.15)
            G.trubka([[x, y + 6.7, z], q], .03, 6)
            G.trubka([[x, y + v - .1, z], (np.array([x, y + 6.7, z]) + q * 2) / 3 + [0, .02, 0]], .012, 4)
    podpory = [(a[2:4] + b[2:4]) / 2 for a, b in obl] + [q[2:4] for q in stoz]
    draty = trolejove_vedeni.postav(G, T, np.array(podpory, float))
    uloz("troleje.pkl", dict(draty=draty, stozary=[tuple(map(float, u[2:4])) for a, b in obl for u in (a, b)] + [tuple(map(float, q[2:4])) for q in stoz]))
    print("oblouků", len(obl), "stožárů", len(stoz))
    return obl


def clony(T, s0, s1, strana, barva, h0=.05, h1=4.4, od=None, kop=None, pruh=(1.15, 1.75)):
    """Zakřivené bílé panely zářezu s barevným pruhem a spárami; od = stranová vzdálenost paty od krajní koleje."""
    s, O, n = T.osa(s0, s1, 1.)
    eb = np.interp(s, T.s, T.eb)
    od = 3.0 if od is None else od
    e0 = (od if strana > 0 else eb - od)
    e0 = np.broadcast_to(e0, s.shape).astype(float)
    top = np.full(len(s), h1) if kop is None else np.interp(s, *kop)
    K = 9
    hh = np.linspace(0, 1, K)
    Pt = []
    for q in hh:
        h = h0 + (top - h0) * q
        e = e0 + strana * (.055 * h ** 2 + .02 * h)
        Pt.append(np.c_[O[:, 0] + n[:, 0] * e, O[:, 1] + h, O[:, 2] + n[:, 1] * e])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(O, axis=0), axis=1))]
    for a in range(K - 1):
        ha, hb = h0 + (top - h0) * hh[a], h0 + (top - h0) * hh[a + 1]
        G.b((226, 226, 222), "panel")
        UV = np.stack([np.c_[L[:-1], ha[:-1]], np.c_[L[1:], ha[1:]], np.c_[L[1:], hb[1:]], np.c_[L[:-1], hb[:-1]]], 1)
        A, B, C, D = Pt[a][:-1], Pt[a][1:], Pt[a + 1][1:], Pt[a + 1][:-1]
        if strana > 0:
            G.ctyrky(A, B, C, D, UV)
            G.ctyrky(B, A, D, C, UV[:, [1, 0, 3, 2]])
        else:
            G.ctyrky(B, A, D, C, UV[:, [1, 0, 3, 2]])
            G.ctyrky(A, B, C, D, UV)
    prekazka(Pt[1][:, [0, 2]], O[:, 1] - 1, O[:, 1] + 3)

    def kr(h, dd=.03):
        e = e0 + strana * (.055 * h ** 2 + .02 * h - dd)
        return np.c_[O[:, 0] + n[:, 0] * e, O[:, 1] + h, O[:, 2] + n[:, 1] * e]
    for a, b in (pruh, (3.35, 3.6)):                     # vodorovné pruhy
        m = top > b + .1
        for i, j, v in useky(m):
            if v and j - i > 1:
                A, B = kr(np.full(len(s), a))[i:j], kr(np.full(len(s), b))[i:j]
                G.b(barva, "hladka")
                G.ctyrky(*((A[:-1], A[1:], B[1:], B[:-1]) if strana > 0 else (A[1:], A[:-1], B[:-1], B[1:])))
    for v in np.arange(s0 + .5, s1, 1.25):               # svislé spáry
        t = float(np.interp(v, s, top))
        o = T.bod(v, 0.)
        nn = [np.interp(v, T.s, T.n[:, 0]), np.interp(v, T.s, T.n[:, 1])]
        e_ = float(np.interp(v, s, e0))
        q = []
        for h in np.linspace(h0, t, 6):
            e = e_ + strana * (.055 * h ** 2 + .02 * h - .02)
            q.append([o[0] + nn[0] * e, o[1] + h, o[2] + nn[1] * e])
        G.b(barva, "hladka").trubka(q, .022, 4)
    # horní lem a zábradlí
    e = e0 + strana * (.055 * top ** 2 + .02 * top)
    R = np.c_[O[:, 0] + n[:, 0] * e, O[:, 1] + top, O[:, 2] + n[:, 1] * e]
    G.b(barva, "kov").trubka(R + [0, .03, 0], .05, 6)
    for i in range(0, len(R), 2):
        G.trubka([R[i], R[i] + [0, .95, 0]], .02, 5)
    G.trubka(R + [0, .95, 0], .026, 6)


def prihrada(P, N, w=.55, r=.022, barva=(224, 226, 226)):
    """Trojboký příhradový nosník podél bodů P (n×3), N = vodorovná normála."""
    P = np.asarray(P, float)
    n3 = np.c_[N[:, 0], 0 * N[:, 0], N[:, 1]]
    a, b, c = P + n3 * w / 2, P - n3 * w / 2, P + [0, w * .85, 0]
    G.b(barva, "kov")
    for q in (a, b, c):
        G.trubka(q, r * 1.5, 6)
    for i in range(len(P) - 1):
        for u, v in ((a, c), (b, c), (a, b)):
            G.trubka([u[i], v[i + 1]] if i % 2 else [v[i], u[i + 1]], r, 4)


def stanice_oblouk(T, sa, sb, barva, nosnik=(224, 226, 226), trubka=None, jmeno=""):
    """Zastávka s obloukovými přístřešky: žebra, sklo, příhradové nosníky, velké děrované oblouky nad kolejemi."""
    for strana, sx in ((1, sa), (-1, sb)):
        s0, s1 = sx - 30, sx - 2 if strana > 0 else sx + 28
        if strana < 0:
            s0, s1 = sx + 2, sx + 30
        eb = lambda v: float(np.interp(v, T.s, T.eb))
        def prof(v, u):
            """Tvar žebra: u 0–1 od paty vzadu přes hřbet k okraji nástupiště."""
            th = np.pi * (1.02 - .80 * u)                # od zadní paty nahoru dopředu
            e = 4.25 + 1.75 * -np.cos(th)
            h = .32 + 3.15 * np.sin(np.clip(th, 0, np.pi)) ** .62
            e = 5.55 - 3.35 * u ** 1.25
            h = .32 + 3.05 * np.sin(np.pi / 2 * min(1, u * 1.75)) - .30 * max(0, u - .57) ** 1.4 * 2
            e = e + .45 * np.sin(np.pi * min(1, u * 1.6)) * (1 - u)
            return (e if strana > 0 else eb(v) - e), h
        S = np.arange(s0, s1 + .1, 2.55)
        U = np.linspace(0, 1, 13)
        for v in S:
            q = np.array([T.bod(v, *prof(v, u)) for u in U])
            G.b(barva, "kov").trubka(q, .075, 7)
        q = np.array([[T.bod(v, *prof(v, u)) for u in U] for v in S])
        G.b((176, 200, 204) if barva[2] >= barva[0] else (196, 196, 190), "sklo")
        for a in range(len(S) - 1):
            for k in range(len(U) - 1):
                if k == 0:
                    continue
                A, B, C, D = q[a, k], q[a + 1, k], q[a + 1, k + 1], q[a, k + 1]
                G.ctyr(A, B, C, D)
        for k in (4, 8, 12):
            G.b(trubka if trubka and k == 12 else barva, "kov").trubka(q[:, k], .15 if trubka and k == 12 else .035, 8)
        # lavičky
        for v in np.arange(s0 + 3, s1 - 2, 5.1):
            c = T.bod(v, (4.75 if strana > 0 else eb(v) - 4.75), .72)
            tt = [np.interp(v, T.s, T.t[:, 0]), np.interp(v, T.s, T.t[:, 1])]
            G.b((140, 142, 144), "tahokov").kvadr(c, tt, 2.4, .05, .45, dno=True)
            for u in (-.9, .9):
                G.b((110, 112, 114), "kov").kvadr(c + np.array([tt[0] * u, -.4, tt[1] * u]), tt, .06, .4, .36)
        e = 1.75 if strana > 0 else None
        P = np.array([T.bod(v, (1.9 if strana > 0 else eb(v) - 1.9), 4.55) for v in np.arange(s0 - 3, s1 + 3.1, 1.2)])
        N = np.array([[np.interp(v, T.s, T.n[:, 0]), np.interp(v, T.s, T.n[:, 1])] for v in np.arange(s0 - 3, s1 + 3.1, 1.2)])
        prihrada(P, N, barva=nosnik)
        c = T.bod(s1 - 4 if strana > 0 else s0 + 4, (5.0 if strana > 0 else eb(s0) - 5.0), 0)
        tt = np.array([np.interp(sx, T.s, T.t[:, 0]), np.interp(sx, T.s, T.t[:, 1])]) * strana
        for v in (s0 + 4, (s0 + s1) / 2, s1 - 4):
            c = T.bod(v, (3.1 if strana > 0 else eb(v) - 3.1), 2.92)
            CEDULE.append(dict(t=jmeno, p=c.round(2).tolist(), a=round(float(np.arctan2(-tt[0], -tt[1])), 3), d="zastavka"))
    # velké oblouky přes obě koleje: plnostěnný pás s kruhovými otvory
    m = (sa - 16 + sb + 16) / 2
    for v in np.arange(m - 21, m + 21.1, 10.5):
        eb = float(np.interp(v, T.s, T.eb))
        a, b = eb - 5.9, 5.9
        th = np.linspace(np.pi * 1.0, 0, 27)
        P = np.array([T.bod(v, (a + b) / 2 + (b - a) / 2 * np.cos(t) * (1 + .05 * np.sin(t)), .2 + 6.1 * np.sin(t) ** .72 if np.sin(t) > 0 else .2) for t in th])
        t3 = np.array([np.interp(v, T.s, T.t[:, 0]), 0, np.interp(v, T.s, T.t[:, 1])])
        oblouk_der(P, t3, barva)
        G.b((90, 94, 98), "kov").kvadr(T.bod(v, eb / 2, 5.95), [1, 0], .32, .2, .32, dno=True)


def oblouk_der(P, t3, barva, w=.40, s=.20):
    """Oblouk z plechu: stojina s kruhovými otvory a dvě pásnice."""
    q = np.gradient(P, axis=0)
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    R = np.cross(q, t3)
    R *= np.sign(((P - P.mean(0)) * R).sum(1, keepdims=True))
    a, b = P + R * w / 2, P - R * w / 2
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    z = np.zeros(len(L) - 1)
    uv = np.stack([np.c_[L[:-1], z + w], np.c_[L[1:], z + w], np.c_[L[1:], z], np.c_[L[:-1], z]], 1)
    G.b(barva, "derovana").ctyrky(b[:-1], b[1:], a[1:], a[:-1], uv)
    G.b(barva, "kov")
    for c in (a, b):
        G.ctyrky((c - t3 * s / 2)[:-1], (c - t3 * s / 2)[1:], (c + t3 * s / 2)[1:], (c + t3 * s / 2)[:-1])
        G.ctyrky((c - t3 * s / 2 + R * .018)[1:], (c - t3 * s / 2 + R * .018)[:-1], (c + t3 * s / 2 + R * .018)[:-1], (c + t3 * s / 2 + R * .018)[1:])


def nastupiste(T, sx, strana, e1=5.3, l0=64, l1=2, barva=(196, 190, 176)):
    """Nástupiště 24 cm nad kolejnicí: kamenná hrana, dlažba, rampy na koncích."""
    v = .24
    s = np.r_[np.arange(sx - l0, sx + l1, 2.), sx + l1] if strana > 0 else np.r_[np.arange(sx - l1, sx + l0, 2.), sx + l0]
    eb = np.interp(s, T.s, T.eb)
    E = lambda e: (np.full(len(s), e) if strana > 0 else eb - e)
    h = np.minimum(v, np.minimum(s - s[0], s[-1] - s) / 3.4 * (v + .1) - .1)
    Q = lambda e, dh=0.: np.array([T.bod(a, b, c + dh) for a, b, c in zip(s, E(e), h)])
    A, A0, B, C = Q(1.36), Q(1.36, -.55), Q(1.76), Q(e1)
    o = 1 if strana > 0 else -1
    def pas(p, q):
        G.ctyrky(*((p[1:], q[1:], q[:-1], p[:-1]) if o > 0 else (p[:-1], q[:-1], q[1:], p[1:])))
    G.b(barva, "beton")
    pas(A, B)
    G.ctyrky(*((A0[1:], A0[:-1], A[:-1], A[1:]) if o > 0 else (A0[:-1], A0[1:], A[1:], A[:-1])))
    D = Q(e1, -.8)
    G.ctyrky(*((D[:-1], D[1:], C[1:], C[:-1]) if o > 0 else (D[1:], D[:-1], C[:-1], C[1:])))
    G.b((158, 146, 136), "parketa")
    pas(B, C)
    F, F2 = Q(1.86, .006), Q(2.26, .006)                 # varovný pás
    G.b((142, 66, 56), "hladka")
    pas(F, F2)
    for i in range(len(s) - 1):
        POCH.append(np.array([[A[i], C[i], C[i + 1]], [A[i], C[i + 1], A[i + 1]]]))


def schody(T):
    """Schodiště z technické mapy: každý stupeň jako blok s výškou podle terénu."""
    L, _ = cary({60407: ""})
    U = shapely.union_all(np.array([l for l in L if l.length < 60], object), grid_size=.01)
    F = shapely.get_parts(shapely.polygonize([U]))
    F = F[~shapely.dwithin(shapely.centroid(F), UZ["schody"], .1)]
    dum = STRtree(np.array([s[2] for s in vystup("plochy.pkl") if s[0] == "dum"], object))
    mm = shapely.minimum_rotated_rectangle(F)
    n = 0
    G.b((178, 173, 163), "beton")
    for f, m in zip(F, mm):
        if m.geom_type != "Polygon" or not .12 < f.area < 9:
            continue
        c = np.asarray(m.exterior.coords)
        a, b = sorted((np.hypot(*(c[1] - c[0])), np.hypot(*(c[2] - c[1]))))
        if not .2 < a < .62 or b < .7 or len(dum.query(f.centroid, predicate="within")):
            continue
        x = np.asarray(f.exterior.coords)
        y = zem(x[:, 0], x[:, 1]).max() + .09
        G.deska(f, float(y), .45)
        n += 1
    print("stupňů schodišť", n)


def lavka_pylon():
    """Šikmý bílý pylon zakřivené lávky se závěsy."""
    V = [q for q in MOSTOVKA if q[0] == 1000170]
    if not V:
        return
    U = shapely.union_all([p.buffer(.05) for _, p, _ in V])
    c = shapely.get_coordinates(U)
    pata = np.array([449., -112.])
    y0 = float(zem(*pata))
    j = np.argmin(np.hypot(*(c - pata).T))
    d = c[j] - pata
    d = d / max(np.linalg.norm(d), .1)
    e = np.array([-d[1], d[0]])
    top = pata + d * 1.5
    yt = y0 + 27
    G.b((236, 238, 238), "kov")
    q0, q1 = [], []
    for s in (-1, 1):
        a, b = [pata[0] + e[0] * s * .9, y0 - .3, pata[1] + e[1] * s * .9], [top[0] + e[0] * s * .25, yt, top[1] + e[1] * s * .25]
        P = np.linspace(a, b, 12)
        (q0 if s < 0 else q1).extend(P)
        G.trubka(P, .19, 10)
    for i in range(1, 12):
        G.trubka([q0[i], q1[i]], .09, 7)
        if i < 11:
            G.trubka([q0[i], q1[i + 1]], .05, 6)
    hr = shapely.get_coordinates(shapely.line_interpolate_point(U.geoms[0].exterior if U.geom_type != "Polygon" else U.exterior, np.linspace(0, 1, 60, endpoint=False), normalized=True))
    st = STRtree([p for _, p, _ in V])
    G.b((214, 216, 218), "kov")
    k = 0
    for h in hr:
        r = np.hypot(*(h - pata))
        if 8 < r < 46 and k % 2 == 0:
            f = V[int(st.nearest(shapely.Point(h)))][2]
            G.trubka([[top[0], yt - .4 - .12 * (k % 14), top[1]], [h[0], float(f(h[0], h[1])) + .1, h[1]]], .022, 5)
        k += 1


def mezikolejni(T, s0, s1, barva):
    """Zábradlí mezi kolejemi u zastávky."""
    with zblizka():
        s = np.arange(s0, s1 + .1, 2.4)
        P = np.array([T.bod(v, float(np.interp(v, T.s, T.eb)) / 2, 0.) for v in s])
        for q in P:
            G.b(barva, "kov").trubka([q - [0, .2, 0], q + [0, 1.05, 0]], .055, 7)
        G.b((206, 208, 210), "kov").trubka(P + [0, 1.08, 0], .042, 7)


def stanice_kridla(T, sa, sb, sloup, trm, strecha, jmeno=""):
    """Zastávka se šikmými sloupy, křídlovými střechami a prostředním stožárem s lany."""
    m = (sa - 15 + sb + 15) / 2
    eb = float(np.interp(m, T.s, T.eb))
    vr = T.bod(m, eb / 2, 0)
    G.b(trm, "kov").trubka([vr - [0, .3, 0], vr + [0, 6, 0], vr + [0, 11.5, 0]], .17, 10)
    G.trubka([vr + [0, 11.5, 0], vr + [0, 13.2, 0]], .06, 7)
    for strana, sx in ((1, sa), (-1, sb)):
        s0, s1 = (sx - 27, sx - 3) if strana > 0 else (sx + 3, sx + 27)
        E = lambda v, e: e if strana > 0 else float(np.interp(v, T.s, T.eb)) - e
        c = (s0 + s1) / 2
        for u in (-6.5, 6.5):
            G.b(sloup, "kov")
            a, b = T.bod(c + u * .86, E(c, 3.9), .1), T.bod(c + u, E(c, 3.3), 3.25)
            G.trubka([a, b], .14, 9)
            G.b(trm, "kov").trubka([T.bod(c + u, E(c, 5.6), 3.75), b, T.bod(c + u, E(c, 1.6), 3.0)], .08, 7)
        # deska střechy: mírně prohnuté křídlo
        X = np.linspace(-9.5, 9.5, 11)
        Q = lambda u, e, h: T.bod(c + u, E(c, e), h + .28 * (u / 9.5) ** 2)
        for a, b in zip(X[:-1], X[1:]):
            for (e0, h0), (e1, h1) in (((1.5, 3.08), (3.4, 3.42)), ((3.4, 3.42), (5.8, 3.92))):
                G.b(strecha, "plexi")
                p = [Q(a, e0, h0), Q(b, e0, h0), Q(b, e1, h1), Q(a, e1, h1)]
                G.ctyr(*(p if strana < 0 else p[::-1]))
        for e, h in ((1.5, 3.08), (5.8, 3.92), (3.4, 3.42)):
            G.b(trm, "kov").trubka([Q(u, e, h) for u in X], .06, 7)
        for u in X[::2]:
            G.trubka([Q(u, 1.5, 3.06), Q(u, 3.4, 3.40), Q(u, 5.8, 3.90)], .045, 6)
            G.b((70, 74, 76), "kov").trubka([Q(u, 2.2, 3.25), vr + [0, 11., 0]], .010, 4)
            G.b(trm, "kov")
        # lampy: vodorovná ramena s koulí
        for v in (s0 - 3, s1 + 3):
            a = T.bod(v, E(v, 5.2), 0)
            G.b(trm, "kov").trubka([a, a + [0, 5.2, 0]], .07, 8)
            t_ = T.bod(v, E(v, 1.9), 4.2)
            G.trubka([T.bod(v, E(v, 6.2), 3.95), T.bod(v, E(v, 5.2), 4.0), t_], .05, 6)
            G.b((238, 240, 236), "svitidlo").kvadr(T.bod(v, E(v, 2.6), 3.74), [1, 0], .30, .30, .30, dno=True)
        # zadní stěna a lavička
        P = [T.bod(c + u, E(c, 5.0), .3) for u in (-5, 5)]
        G.b((190, 206, 206), "sklo").ctyr(P[0], P[1], P[1] + [0, 2.1, 0], P[0] + [0, 2.1, 0])
        tt = [np.interp(c, T.s, T.t[:, 0]), np.interp(c, T.s, T.t[:, 1])]
        G.b((120, 84, 52), "drevo").kvadr(T.bod(c, E(c, 4.6), .72), tt, 5.4, .06, .42, dno=True)
        tt = np.array(tt) * strana
        for v in (s0 + 2, s1 - 2):
            CEDULE.append(dict(t=jmeno, p=T.bod(v, E(v, 3.0), 2.75).round(2).tolist(), a=round(float(np.arctan2(-tt[0], -tt[1])), 3), d="zastavka"))


def stanice_nova(T, sa, sb, jmeno, hor=.3):
    """Jednoduché nové zastávky (prodloužení do Slivence, most v Hlubočepích)."""
    for strana, sx in ((1, sa), (-1, sb)):
        s0, s1 = (sx - 26, sx - 14) if strana > 0 else (sx + 14, sx + 26)
        E = lambda v, e: e if strana > 0 else float(np.interp(v, T.s, T.eb)) - e
        c = (s0 + s1) / 2
        tt = np.array([np.interp(c, T.s, T.t[:, 0]), np.interp(c, T.s, T.t[:, 1])])
        for u in (-5, 0, 5):
            q = T.bod(c + u, E(c, 4.4), hor)
            G.b((70, 74, 80), "kov").kvadr(q, tt, .12, 2.6, .12)
        G.b((78, 82, 88), "kov").kvadr(T.bod(c, E(c, 3.7), hor + 2.6), tt, 12, .16, 2.3, dno=True)
        P = [T.bod(c + u, E(c, 4.5), hor + .15) for u in (-5, 5)]
        G.b((196, 210, 212), "sklo").ctyr(P[0], P[1], P[1] + [0, 2.2, 0], P[0] + [0, 2.2, 0])
        G.b((128, 90, 56), "drevo").kvadr(T.bod(c, E(c, 4.05), hor + .42), tt, 4.6, .06, .42, dno=True)
        q = T.bod(sx - 2 if strana > 0 else sx + 2, E(sx, 2.6), hor)
        G.b((196, 200, 204), "kov").trubka([q, q + [0, 3.1, 0]], .035, 7)
        t2 = tt * strana
        for v in (c - 4, c + 4):
            CEDULE.append(dict(t=jmeno, p=T.bod(v, E(v, 3.6), hor + 2.42).round(2).tolist(), a=round(float(np.arctan2(-t2[0], -t2[1])), 3), d="zastavka"))


GAB = []


def prujezd(T):
    """Průjezdný profil trati: nic z mapy (plot, zeď, clona) nesmí stát v kolejích; u portálů se čistí celá šířka zářezu."""
    from koleje import PORTALY
    P = []
    kraje = [(0., PORTALY[0][0])] + [(a[1], b[0]) for a, b in zip(PORTALY[:-1], PORTALY[1:])] + [(PORTALY[-1][1], T.s[-1])]
    for a, b in kraje:
        a, b = max(0, a - 7), min(T.s[-1], b + 7)
        s = np.r_[np.arange(a, b, 2.), b]
        eb = np.interp(s, T.s, T.eb)
        el, ep = np.minimum(eb, 0) - 1.95, np.maximum(eb, 0) + 1.95
        for s0, s1, l, p in PORTALY:                     # 18 m před portálem až ke stěnám
            m = (s > s0 - 18) & (s <= s0 + 7.1) | (s >= s1 - 7.1) & (s < s1 + 18)
            el[m], ep[m] = l - .9, p + .9
        L, R = T.bod(s, el)[:, [0, 2]], T.bod(s, ep)[:, [0, 2]]
        P += [shapely.Polygon([L[i], L[i + 1], R[i + 1], R[i]]).buffer(.02) for i in range(len(s) - 1)]
    g = shapely.union_all(np.array(P, object))
    shapely.prepare(g)
    GAB[:] = [g]


def mimo_trat(l, nejmin=.8):
    """Části čáry mimo průjezdný profil trati."""
    if not l.intersects(GAB[0]):
        return [l]
    return [q for q in shapely.get_parts(shapely.difference(l, GAB[0])) if q.geom_type == "LineString" and q.length > nejmin]


def hlukove_steny(T):
    """Protihlukové stěny (IPR, výška v datech) podle místa: průsvitné u trati, dřevěné a betonové jinde."""
    O = json.load(open(W + "objekty.json"))
    n = 0
    from velke import podle_snimku
    for w in O["hluk"]:
        P = np.array(w[2], float) * [1, -1]
        if podle_snimku(sys.modules[__name__], P):       # stěny u K Barrandovu mají vlastní tvar
            n += 1
            continue
        h = float(np.clip(w[1] if isinstance(w[1], (int, float)) else 3., 1.5, 6))
        l = LineString(P)
        if l.length < 3:
            continue
        for l in mimo_trat(l, 2.):
            P = shapely.get_coordinates(shapely.segmentize(l, 4.))
            s, e, d = T.stan(P[len(P) // 2])
            y = zem(P[:, 0], P[:, 1]) + .1
            n += 1
            yk = koruna(P, y, True, .3)
            if d < 12 and 1560 < s < 2130:               # průsvitné zelené panely s vodorovnými vlákny na betonovém soklu, sloupky mírně vykloněné
                zed(P, y - .4, y + .5, .3, (150, 146, 136), rimsa=True)
                D = np.gradient(P, axis=0)
                D /= np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9)
                k = np.c_[-D[:, 1], D[:, 0]] * (.22 if e > 0 else -.22)
                hh = max(h, 3.4)
                a, b = np.c_[P[:, 0], y + .56, P[:, 1]], np.c_[P[:, 0] + k[:, 0], y + hh, P[:, 1] + k[:, 1]]
                c = a + (b - a) * .5
                G.b((132, 196, 168), "plexi")
                for u, v in ((a, c), (c, b)):
                    G.ctyrky(u[:-1], u[1:], v[1:], v[:-1])
                for q0, q1 in zip(a, b):
                    G.b((158, 164, 160), "kov").trubka([q0 - [0, .3, 0], q1 + (q1 - q0) * .015], .062, 7)
                G.trubka(b, .035, 6)
                G.trubka(c, .028, 5)
                G.trubka(a, .03, 5)
            elif d < 14 and 2830 < s < 3200:
                zed(P, y - .4, yk + h, .18, (74, 58, 46), "drevo", rimsa=False)
            else:
                zed(P, y - .4, yk + h, .22, (176, 172, 162), "lamely")
    print("hlukové stěny", n)


def branky(casti, zed_=False):
    """Plot přes konec schodiště má branku, zeď tam končí: technická mapa kreslí jejich čáry průběžně."""
    if "branky" not in UZ:
        for jm, vule in (("branky", .12), ("u_zdi", -.3)):
            o = []
            for r in vystup("uzly/reseni.pkl")["ramena"]:
                a, b, d, e = (np.asarray(r[j], float) for j in "abde")
                a, b, e = a - d * 1.6, b + d * 1.6, e * (r["w"] / 2 + vule)
                o.append(shapely.Polygon([a - e, b - e, b + e, a + e]))
            UZ[jm] = STRtree(o + brany.vyrezy(brany.nacti()))
    t = UZ["u_zdi" if zed_ else "branky"]
    o = []
    for q in casti:
        j = t.query(q, predicate="intersects")
        if len(j):
            q = shapely.difference(q, shapely.union_all(t.geometries[j]))
        o += [g for g in shapely.get_parts(q) if g.geom_type == "LineString" and g.length > .3]
    return o


_VZ = []


def zidka_vyska(P, nn):
    """Výška volné zídky z modelu povrchu; None, když ji zakrývá zeleň nebo dům (okolí je taky vysoko)."""
    if not _VZ:
        from domy_dnes import povrch
        H, Z = povrch()
        D = H - Z
        _VZ.extend([D, cv2.dilate(D, np.ones((2, 2), np.uint8))])
    D, M = _VZ
    u = np.linspace(0, len(P) - 1, max(3, len(P) * 4))
    i = np.minimum(u.astype(int), len(P) - 2)
    q, m = P[i] + (P[i + 1] - P[i]) * (u - i)[:, None], nn[i]
    f = lambda A, c: A[np.clip(((c[:, 1] - Z0) * 2).astype(int), 0, A.shape[0] - 1), np.clip(((c[:, 0] - X0) * 2).astype(int), 0, A.shape[1] - 1)]
    o = np.minimum(f(D, q + m * 1.6), f(D, q - m * 1.6))
    h = f(M, q)[o < .5]
    return float(np.clip(np.median(h), .25, 3.)) if len(h) > max(3, .3 * len(q)) and np.median(h) < 4 else None


def ploty_a_zdi(T):
    """Ploty, zábradlí, svodidla a volné zdi z technické mapy."""
    L, K = cary({61209: "", 61530: "", 71522: "", 71540: "", 81214: ""})
    dumy = np.array([s[2] for s in vystup("plochy.pkl") if s[0] == "dum"], object)
    td = STRtree(dumy)
    bl = shapely.union_all(dumy[td.query(shapely.box(X0, Z0, X1, Z1))]) if False else None
    hr = np.array([s[2] for s in vystup("plochy.pkl") if s[0] == "hriste"], object)
    th = STRtree(hr)
    st = defaultdict(float)
    mst = shapely.union_all([p for _, p, _ in MOSTOVKA]).buffer(.7)   # čáry na mostech kreslí zabradli_mostu ve výšce mostovky
    shapely.prepare(mst)
    for l, k in ((q, k) for l, k in zip(L, K) for q in (branky(mimo_trat(l)) if k == 61209 else mimo_trat(l))):
        if l.intersects(UZ["okoli"]) and k in (61530, 61209):  # zábradlí a zídky schodišť a ramp staví stavby_uzly.py
            l = shapely.difference(l, UZ["okoli"])
            l = max(shapely.get_parts(l), key=lambda g: g.length) if not l.is_empty else l
        if l.intersects(mst):
            l = shapely.difference(l, mst)
            l = max(shapely.get_parts(l), key=lambda g: g.length) if not l.is_empty else l
        if l.is_empty or l.length < .8:
            continue
        P = shapely.get_coordinates(l)
        m = P[len(P) // 2]
        s, e, d = T.stan(m)
        if k == 61209:
            j = td.query(shapely.Point(m), predicate="within")
            if len(j):
                continue
            if len(th.query(l, predicate="dwithin", distance=1.2)):
                plot(P, 3.2, "pletivo", (74, 104, 84))
            elif m[0] > 1450 or m[1] < -420 or m[1] > 700 or m[0] < -1200:
                plot(P, 1.5, "pletivo" if int(m[0] * 7 + m[1]) % 3 else "tyce", (92, 100, 94) if int(m[0]) % 2 else (70, 72, 74))
            else:
                plot(P, 1.7, "pletivo", (88, 112, 94))
        elif k == 61530:
            if d < 6.5 and T.eb[T.i(s)] - .5 < e < .5:
                continue
            zabradli_trubky(P, 1.05, (112, 118, 122), 1.9, 2)
        elif k in (71522, 71540):
            Q = shapely.get_coordinates(shapely.segmentize(l, 2.))
            y = zem(Q[:, 0], Q[:, 1])
            dd = np.gradient(Q, axis=0)
            dd /= np.maximum(np.linalg.norm(dd, axis=1, keepdims=True), 1e-9)
            nn = np.c_[-dd[:, 1], dd[:, 0]]
            G.b((168, 172, 174), "kov")
            for o in (1, -1):
                G.tazeni(np.c_[Q[:, 0], y, Q[:, 1]][::o], nn[::o] * o, [(.04, .46), (.10, .52), (.04, .59), (.10, .66), (.04, .74)][::1])
            for q, yy in zip(Q, y):
                G.kvadr([q[0], yy - .2, q[1]], [1, 0], .08, .9, .08)
        elif k == 81214:
            pass
        st[k] += l.length
    print("ploty a zábradlí", {k: round(v) for k, v in st.items()})
    # opěrné zdi: římsa podél horní hrany
    n = 0
    for druh, l in ((d, q) for d, l in vystup("zdi.pkl") for q in branky(mimo_trat(l, .3), True)):
        if l.length < 1:
            continue
        if l.intersection(mst).length > .6 * l.length or l.intersection(UZ["okoli"]).length > .5 * l.length:
            continue
        P = shapely.get_coordinates(shapely.segmentize(l, 2.))
        d = np.gradient(P, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        nn = np.c_[-d[:, 1], d[:, 0]]
        a, b = zem(*(P + nn * 1.4).T), zem(*(P - nn * 1.4).T)
        v = np.abs(a - b)
        s, e, dd = T.stan(P[len(P) // 2])
        if druh == "zed" and np.median(v) < .4:          # volně stojící zídka
            if len(td.query(l, predicate="dwithin", distance=.3)):
                continue
            vz = zidka_vyska(P, nn)
            if vz is None:                               # koruny stromů měření zakrývají: u hřiště podezdívka plotu, jinde běžná zídka
                vz = .3 if len(th.query(l, predicate="dwithin", distance=1.)) else .9
            zed(P, np.minimum(a, b) - .3, rovna_koruna(P, np.maximum(a, b)) + vz, .28 if vz > .5 else .2, (176, 170, 158), "beton", rimsa=vz > .5)
            n += 1
        elif np.median(v) > .35:
            zed(P, np.minimum(a, b) - .3, rovna_koruna(P, np.maximum(a, b)) + .28, .32, (166, 161, 152), "kamen" if P[0][0] > 1380 and P[0][1] < -500 else "beton")
            n += 1
    print("zdí", n)


def uloz_vse(prazce, tun, podchody=()):
    bl, hr, info = defaultdict(list), [], []
    vel, ven = [0, 0], []
    for i, j, bliz, P, UV, N, C, I in G.bunky():
        ven.append((i, j, bliz, P.astype(np.float32), UV.astype(np.float32), N.astype(np.float16), C.astype(np.uint8), I.astype(np.uint32)))
        o, nv, nt = zabal(i, j, P, UV, N, C, I)
        jm = "%s_%d_%d" % ("sh"[not bliz], i, j)
        (bl[i >> 1, j >> 1] if bliz else hr).append((jm, o))
        info.append([int(bliz), i, j, *[round(float(x), 1) for x in np.r_[P.min(0), P.max(0)]], nt])
        vel[bliz] += nt
    uloz("stavby_sit.pkl", ven)                          # pro vývoz do Unrealu
    B = defaultdict(list)
    for x, y, z, a in prazce:
        B[int(x // 128), int(z // 128)].append((x, y, z, a))
    v = 0
    for k, p in bl.items():
        v += sklad("s_%d_%d" % k, p)
    v2 = sklad("s_hrube", hr)
    json.dump(dict(bunky=info, cedule=CEDULE, tunely=tun, podchody=podchody), open(W + "stavby.json", "w"), ensure_ascii=False, separators=(",", ":"))
    np.asarray(prazce, np.float32).tofile(W + "prazce.bin")
    otv = STRtree([LineString(h).buffer(.18, cap_style="flat") for v in vystup("uzly/reseni.pkl")["pruchody"] for h in v["hrany"]])
    for p in vystup("plochy.pkl"):                       # domy podle zaměřeného půdorysu
        if p[0] == "dum":
            for g in shapely.get_parts(p[2]):
                for h in [g.exterior, *g.interiors]:
                    h = h.simplify(.06)
                    if len(h.coords) < 3:
                        continue
                    j = otv.query(h, predicate="intersects")   # v otvoru průchodu dům nestojí, i když z něj zbyl úzký proužek
                    h = shapely.difference(LineString(h.coords), shapely.union_all(otv.geometries[j])) if len(j) else h
                    for q in shapely.get_parts(h):
                        prekazka(shapely.get_coordinates(q), -300., 900.)
    K = np.concatenate(KOL)
    K = K[np.hypot(K[:, 2] - K[:, 0], K[:, 3] - K[:, 1]) > .02]
    K = K[np.lexsort((K[:, 1] // 16, K[:, 0] // 16))]
    np.round(K * 50).clip(-2 ** 31, 2 ** 31 - 1).astype(np.int32).T.tofile(W + "kolize.bin")
    print("překážek", len(K))
    np.round(np.concatenate(POCH) * 100).astype(np.int32).tofile(W + "pochozi.bin")
    print("stavby: buněk", len(info), "trojúhelníků daleko/blízko", vel, "bloků", len(bl), "%.1f + %.1f MB" % (v2 / 1e6, v / 1e6), "pražců", len(prazce))


UZ = {}


def nacti_uzly():
    """Řešení víceúrovňových míst a okolí, kde si zábradlí a zdi staví samo."""
    import podchody
    with open(OUT + "uzly/reseni.pkl", "rb") as f:
        R = pickle.load(f)
    sch = [r["obrys"] for r in R["ramena"]]
    zar = [podchody.obrys(z, rozsir=.9) for p in R["podchody"] for k in p["konce"] for z in k.get("zarezy", ())]
    UZ["schody"] = shapely.union_all(sch + zar)
    UZ["okoli"] = shapely.union_all([g.buffer(.42) for g in sch] + [g.buffer(.42) for g, _ in R["podesty"]] + zar)
    shapely.prepare(UZ["okoli"])
    return R


def main():
    T = Trat()
    from stavby_uzly import Uzly
    uzly = Uzly(sys.modules[__name__], nacti_uzly())
    A, B = T.stops, T.stopsB
    print({k: (round(v), round(B.get(k, 0))) for k, v in A.items()})
    mosty()
    # lávka přes Štěpařskou, lávka u stanice Chaplinovo náměstí, lávka přes K Barrandovu u Lidlu
    pr = np.concatenate([koleje(T), vlakove_koleje()])
    Tn = tunely(T)
    print("tunely", [(round(t[0]), round(t[1]), t[3].mean().round(1), t[4].mean().round(1)) for t in Tn])
    troleje(T, Tn)
    st = lambda n: (A[n], B[n])
    bila, cerv, modr, oranz = (232, 232, 228), (150, 36, 34), (34, 74, 150), (226, 120, 30)
    stanice_oblouk(T, *st("Sídliště Barrandov"), bila, trubka=(206, 92, 44), jmeno="Sídliště Barrandov")
    stanice_oblouk(T, *st("Chaplinovo náměstí"), cerv, jmeno="Chaplinovo náměstí")
    stanice_oblouk(T, *st("K Barrandovu"), modr, jmeno="K Barrandovu")
    stanice_kridla(T, *st("Poliklinika Barrandov"), (24, 62, 58), (116, 190, 60), (40, 96, 150), "Poliklinika Barrandov")
    stanice_kridla(T, *st("Geologická"), (196, 92, 24), (226, 130, 34), (150, 98, 58), "Geologická")
    for n, b_ in (("Sídliště Barrandov", bila), ("Chaplinovo náměstí", cerv), ("K Barrandovu", modr), ("Poliklinika Barrandov", (92, 160, 70)), ("Geologická", oranz)):
        a_, b2 = sorted((A[n] - 32, B[n] + 32)) if False else (min(A[n] - 32, B[n] - 1), max(A[n] + 1, B[n] + 32))
        mezikolejni(T, a_, b2, b_)
    for n in ("Slivenec", "Holyně", "Náměstí Olgy Scheinpflugové", "Hlubočepy"):
        stanice_nova(T, *st(n), n)
    for n in A:
        if n in B and n != "Zlíchov":
            l = 64 if n in ("Sídliště Barrandov", "Chaplinovo náměstí", "K Barrandovu", "Poliklinika Barrandov", "Geologická") else 66
            nastupiste(T, A[n], 1, 5.4, l if A[n] > 62 else A[n], 2 if A[n] > 5 else 0)
            nastupiste(T, B[n], -1, 5.4, l, 2 if B[n] > 5 else 0)
    schody(T)
    lavka_pylon()
    from koleje import clony_useky
    for s0, s1, strana, kop, b_ in clony_useky(T.o):
        clony(T, s0, s1, strana, dict(cervena=cerv, modra=modr, zelena=(96, 176, 92))[b_], kop=kop)
    prujezd(T)
    hlukove_steny(T)
    ploty_a_zdi(T)
    brany.postav(sys.modules[__name__])
    osy = uzly.vse()
    from drobne import Drobne
    from velke import Velke
    dr = Drobne(sys.modules[__name__])
    dr.vse()
    Velke(sys.modules[__name__], dr).vse()
    uloz_vse(pr, [tunel_osa(T, *t) for t in Tn], osy)


if __name__ == "__main__":
    sys.exit(main())
