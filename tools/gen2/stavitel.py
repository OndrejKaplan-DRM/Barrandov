"""Stavebnice statické geometrie po buňkách: kvádry, tažené profily, trubky, desky. Barvy sRGB 0–255, druh povrchu určuje shader."""
from collections import defaultdict

import numpy as np
import shapely

from spolecne import BUNKA

DRUH = {n: i for i, n in enumerate(["hladka", "beton", "kov", "drevo", "sklo", "cihla", "kamen", "pletivo", "tyce", "lamely", "panel", "sterk", "asfalt", "dlazba", "svitidlo", "tahokov", "plexi", "kostky", "derovana", "parketa", "trapez", "omitka", "drat", "zula", "zamkova", "plachta", "sklo_linky"])}


ABSOLUTNI = [DRUH[n] for n in ("tyce", "derovana", "drat")]
PRUHLEDNE = [DRUH[n] for n in ("sklo", "pletivo", "tyce", "tahokov", "plexi", "derovana", "drat", "sklo_linky")]


class Stavitel:
    def __init__(self):
        self.c = defaultdict(lambda: [[], [], [], [], [], 0])      # xyz, uv, normála+druh, barva, indexy, počet
        self.barva, self.druh = (150, 150, 150), 0
        self.blizko = False
        self.sv = 255                                           # kolik oblohy je v místě vidět (0–255): podloubí, průchody

    def b(self, barva, druh="hladka"):
        self.barva, self.druh = barva, DRUH[druh]
        return self

    def pridej(self, P, UV, N, I):
        """Obecná síť; do buňky podle těžiště."""
        P = np.asarray(P, float)
        if not len(I):
            return
        if np.ptp(P[:, 0]) > 70 or np.ptp(P[:, 2]) > 70:       # velkou síť rozdělit po trojúhelnících
            I = np.asarray(I).reshape(-1, 3)
            t = P[I].mean(1)[:, [0, 2]] // BUNKA
            u = np.unique(t, axis=0)
            if len(u) > 1:
                N = np.broadcast_to(np.asarray(N, float), P.shape)
                UV = np.asarray(UV, float)
                for q in u:
                    J = I[(t == q).all(1)]
                    v, inv = np.unique(J, return_inverse=True)
                    self._vloz(P[v], UV[v], N[v], inv.reshape(-1, 3), int(q[0]), int(q[1]))
                return
        m = P.mean(0)
        self._vloz(P, UV, N, I, int(m[0] // BUNKA), int(m[2] // BUNKA))

    def _vloz(self, P, UV, N, I, ci, cj):
        k = self.c[ci, cj, self.blizko]
        n = len(P)
        k[0].append(P)
        k[1].append(np.asarray(UV, float))
        k[2].append(np.c_[np.broadcast_to(np.asarray(N, float), (n, 3)), np.full(n, self.druh)])
        k[3].append(np.tile(np.r_[self.barva, self.sv], (n, 1)))
        k[4].append(np.asarray(I).reshape(-1) + k[5])
        k[5] += n

    def ctyr(self, a, b, c, d, uv=None):
        """Čtyřúhelník a→b→c→d proti směru hodin při pohledu zvenku."""
        P = np.array([a, b, c, d], float)
        n = np.cross(P[1] - P[0], P[3] - P[0])
        l = np.linalg.norm(n)
        if l < 1e-9:
            n = np.cross(P[2] - P[1], P[3] - P[1])
            l = np.linalg.norm(n)
            if l < 1e-9:
                return
        n = n / l
        if uv is None:
            w, h = np.linalg.norm(P[1] - P[0]), np.linalg.norm(P[3] - P[0])
            uv = [[0, h], [w, h], [w, 0], [0, 0]]
        self.pridej(P, uv, n, [[0, 1, 2], [0, 2, 3]])

    def ctyrky(self, A, B, C, D, UV=None):
        """Mnoho čtyřúhelníků najednou (n×3)."""
        A, B, C, D = (np.asarray(x, float) for x in (A, B, C, D))
        n = np.cross(B - A, D - A)
        l = np.linalg.norm(n, axis=1, keepdims=True)
        n2 = np.cross(C - B, D - B)
        n = np.where(l > 1e-8, n, n2)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        w, h = np.linalg.norm(B - A, axis=1), np.linalg.norm(D - A, axis=1)
        z = np.zeros_like(w)
        if UV is None:
            UV = np.stack([np.c_[z, h], np.c_[w, h], np.c_[w, z], np.c_[z, z]], 1)
        ce = ((A + C) / 2)[:, [0, 2]] // BUNKA
        for u in np.unique(ce, axis=0):
            m = (ce == u).all(1)
            P = np.stack([A[m], B[m], C[m], D[m]], 1).reshape(-1, 3)
            k = m.sum()
            I = (np.arange(k)[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])[None]).reshape(-1, 3)
            c = self.c[int(u[0]), int(u[1]), self.blizko]
            c[0].append(P)
            c[1].append(np.asarray(UV)[m].reshape(-1, 2))
            c[2].append(np.c_[np.repeat(n[m], 4, 0), np.full(4 * k, self.druh)])
            c[3].append(np.tile(np.r_[self.barva, self.sv], (4 * k, 1)))
            c[4].append(I.reshape(-1) + c[5])
            c[5] += 4 * k

    def kvadr(self, s, ex, w, h, d, dno=False):
        """Kvádr: s = střed spodní hrany (x, y, z), ex = směr šířky v rovině (x, z), w × h × d."""
        ex = np.array([ex[0], 0, ex[1]], float)
        ez = np.array([-ex[2], 0, ex[0]])
        s = np.asarray(s, float)
        q = lambda a, b, c: s + ex * a * w / 2 + ez * c * d / 2 + np.array([0, b * h, 0])
        F = [(q(-1, 0, 1), q(1, 0, 1), q(1, 1, 1), q(-1, 1, 1)), (q(1, 0, -1), q(-1, 0, -1), q(-1, 1, -1), q(1, 1, -1)), (q(1, 0, 1), q(1, 0, -1), q(1, 1, -1), q(1, 1, 1)), (q(-1, 0, -1), q(-1, 0, 1), q(-1, 1, 1), q(-1, 1, -1)), (q(-1, 1, 1), q(1, 1, 1), q(1, 1, -1), q(-1, 1, -1))]
        if dno:
            F.append((q(-1, 0, -1), q(1, 0, -1), q(1, 0, 1), q(-1, 0, 1)))
        for f in F:
            self.ctyr(*f)

    def tazeni(self, S, N, prof, uzavri=False, u0=0., konce=False):
        """Tažený profil: S (n×3) osa, N (n×2) normála doprava v rovině, prof [(stranou, výška)] po směru zleva doprava při pohledu dopředu."""
        S, N = np.asarray(S, float), np.asarray(N, float)
        L = u0 + np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]
        Q = [np.c_[S[:, 0] + N[:, 0] * e, S[:, 1] + h, S[:, 2] + N[:, 1] * e] for e, h in prof]
        v = np.r_[0, np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(prof[:-1], prof[1:])])]
        for k in range(len(prof) - 1):
            a, b = Q[k], Q[k + 1]
            m = len(S) - 1
            UV = np.stack([np.c_[L[:-1], np.full(m, v[k])], np.c_[L[:-1], np.full(m, v[k + 1])], np.c_[L[1:], np.full(m, v[k + 1])], np.c_[L[1:], np.full(m, v[k])]], 1)
            self.ctyrky(a[:-1], b[:-1], b[1:], a[1:], UV)
        if konce:
            for i, o in ((0, 1), (len(S) - 1, -1)):
                P = [q[i] for q in Q][::o]
                for k in range(1, len(P) - 1):
                    self.pridej([P[0], P[k], P[k + 1]], [[0, 0], [0, 1], [1, 1]], np.cross(P[k] - P[0], P[k + 1] - P[0]) / max(np.linalg.norm(np.cross(P[k] - P[0], P[k + 1] - P[0])), 1e-9), [[0, 1, 2]])

    def trubka(self, P, r, n=8):
        """Trubka podél lomené čáry; r = poloměr, nebo poloměry v bodech."""
        P = np.asarray(P, float)
        R, r = np.broadcast_to(np.asarray(r, float), len(P))[:, None, None], float(np.max(r))
        T = np.gradient(P, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        up = np.where(np.abs(T[:, 1:2]) > .92, np.array([[1., 0, 0]]), np.array([[0, 1., 0]]))
        X = np.cross(T, up)
        X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-9)
        for i in range(1, len(X)):                       # bez překroucení
            if X[i] @ X[i - 1] < 0:
                X[i] = -X[i]
        Y = np.cross(X, T)
        a = np.arange(n + 1) / n * 2 * np.pi
        D = X[:, None] * np.cos(a)[None, :, None] + Y[:, None] * np.sin(a)[None, :, None]
        V = P[:, None] + D * R
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(n), indexing="ij")
        q = (i * (n + 1) + j).ravel()
        I = np.concatenate([np.stack([q, q + 1, q + n + 1], 1), np.stack([q + 1, q + n + 2, q + n + 1], 1)])
        UV = np.stack(np.meshgrid(L, a * r, indexing="ij"), -1).reshape(-1, 2)
        if self.druh == DRUH["drat"]:                    # tenký drát: shader zná poloměr (mm) a v dálce ho drží na šířce bodu obrazu, jen průhlednější
            UV[:, 1] = r * 1000
        for s in range(0, len(P) - 1, 24):               # dlouhé trubky po kusech kvůli buňkám
            e = min(len(P) - 1, s + 24)
            m = (I[:, 0] // (n + 1) >= s) & (I[:, 0] // (n + 1) < e)
            self.pridej(V[s:e + 1].reshape(-1, 3), UV[s * (n + 1):(e + 1) * (n + 1)], D[s:e + 1].reshape(-1, 3), I[m] - s * (n + 1))

    def deska(self, p, y, dolu=None, meritko=1., uv=None):
        """Vodorovná deska z polygonu (x, z) ve výšce y; dolu = tloušťka (přidá boky a spodek); uv = vlastní souřadnice vzoru f(x, z)."""
        for q in shapely.get_parts(p):
            if q.geom_type != "Polygon" or q.area < 1e-3:
                continue
            q = shapely.set_precision(q, .002)
            t = shapely.get_parts(shapely.constrained_delaunay_triangles(q))
            if not len(t):
                continue
            a = shapely.get_coordinates(t).reshape(-1, 4, 2)[:, :3]
            ar = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1])
            a[ar > 0] = a[ar > 0][:, ::-1]
            f = y if callable(y) else (lambda x, z: np.full(np.shape(x), float(y)))
            V = a.reshape(-1, 2)
            Y = f(V[:, 0], V[:, 1])
            I = np.arange(len(V)).reshape(-1, 3)
            self.pridej(np.c_[V[:, 0], Y, V[:, 1]], V * meritko if uv is None else uv(V[:, 0], V[:, 1]), [0, 1, 0], I)
            if dolu:
                self.pridej(np.c_[V[:, 0], Y - dolu, V[:, 1]], V * meritko, [0, -1, 0], I[:, ::-1])
                for r in [q.exterior, *q.interiors]:
                    c = np.asarray(r.coords)
                    if r.is_ccw != (r is q.exterior):
                        c = c[::-1]
                    A, B = c[:-1], c[1:]                 # ccw v (x, z dolů) = při pohledu shora po směru
                    yA, yB = f(A[:, 0], A[:, 1]), f(B[:, 0], B[:, 1])
                    self.ctyrky(np.c_[B[:, 0], yB - dolu, B[:, 1]], np.c_[A[:, 0], yA - dolu, A[:, 1]], np.c_[A[:, 0], yA, A[:, 1]], np.c_[B[:, 0], yB, B[:, 1]])

    def bunky(self):
        for (i, j, bl), k in self.c.items():
            if k[5]:
                yield i, j, bl, *(np.concatenate(k[q]) for q in range(5))


def posun_vzoru(UV, druh):
    """Souřadnice vzoru do kladných čísel po celých periodách; výška tyčí a stojin s otvory a poloměr drátu jsou skutečná čísla, ty se neposouvají."""
    ab, uv = np.isin(druh, ABSOLUTNI), np.array(UV, float)
    uv[:, 0] -= np.floor(uv[:, 0].min() / 60) * 60
    if (~ab).any():
        uv[~ab, 1] -= np.floor(uv[~ab, 1].min() / 60) * 60
    return uv


def zabal(i, j, P, UV, N, C, I):
    """Uložení buňky: kvantované vrcholy (5 mm), stejný rozsah jako domy."""
    import struct
    v = np.round(np.c_[(P[:, 0] - i * BUNKA + 100) * 200, (P[:, 1] + 163.84) * 200, (P[:, 2] - j * BUNKA + 100) * 200]).astype(np.int64)
    assert v.min() >= 0 and v.max() < 65536, (i, j, v.min(0), v.max(0))
    uv = posun_vzoru(UV, N[:, 3])
    uv = np.round(uv * 200) % 65536
    kl = np.c_[v, uv, np.round(N[:, :3] * 127), N[:, 3], C[:, :4]].astype(np.int64)
    u, inv = np.unique(kl, axis=0, return_inverse=True)
    I = inv.reshape(-1)[I].reshape(-1, 3)
    I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
    pr = np.isin(u[I[:, 0], 8], PRUHLEDNE)
    no = int((~pr).sum())
    I = np.concatenate([I[~pr], I[pr]]).reshape(-1)
    _, prv = np.unique(I, return_index=True)
    por = np.unique(I)[np.argsort(prv)]
    m = np.zeros(len(u), np.int64)
    m[por] = np.arange(len(por))
    u, I = u[por], m[I]
    o = struct.pack("<III", len(u), len(I) // 3, no)
    for a in range(5):
        d = np.diff(u[:, a], prepend=0)
        d = ((d + 32768) & 65535) - 32768
        d = ((d << 1) ^ (d >> 63)) & 65535
        o += (d & 255).astype(np.uint8).tobytes() + (d >> 8).astype(np.uint8).tobytes()
    for a in range(5, 13):
        o += (np.diff(u[:, a], prepend=0) & 255).astype(np.uint8).tobytes()
    d = np.r_[0, np.maximum.accumulate(I)[:-1] + 1] - I
    o += (d & 255).astype(np.uint8).tobytes() + (d >> 8 & 255).astype(np.uint8).tobytes() + (d >> 16).astype(np.uint8).tobytes()
    return o, len(u), len(I) // 3
