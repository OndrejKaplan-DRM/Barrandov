"""Osy cest, které vedou přes hranu zdi, dostanou novou trasu po povrchu, kudy se opravdu dá jít.

Čára cesty z mapy bývá o metr až dva vedle: u zářezu tramvaje, rampy garáže nebo opěrné zdi pak chodec vyletí o patro výš. Kde výška hotové sítě povrchu
na ose skočí o víc než půl kroku, najde se v okolí nejkratší cesta po čtvercích 25 cm: jen přes hrany, které člověk překročí, mimo domy, zdi, ploty a kmeny,
raději po chodníku než po trávě a blízko původní ose. Volá site.py; python3 chuze.py jen vypíše, co by se změnilo.
"""
import os
import sys

import numpy as np
import shapely
import shapely.ops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from shapely import LineString, STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen2"))
from povrch_tin import PovrchTin  # noqa: E402

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
KROK, SKOK, PRESAH, OKOLI = .25, .45, 12., (6., 14.)     # čtverec, co už je zeď, kolik osy před a za místem, šířka hledání
STOUPANI = .34                                           # nejvyšší rozdíl výšky sousedních čtverců (schody i strmá pěšina projdou)
CENA = dict(chodnik=1., zpevnena=1.05, schody=1., hriste=1.3, vozovka=1.6, parkoviste=1.6, stavba=2., trava=1.9, les=2.4, pole=2.4, trat=9., zeleznice=30.)
ZAVRENO = ("dum", "voda", "bazen")


def body(l, k=.1):
    s = np.append(np.arange(0, l.length, k), l.length)
    return s, shapely.get_coordinates(shapely.line_interpolate_point(l, s))


def skok(s, h, mez):
    d, d2 = np.nan_to_num(np.abs(np.diff(h))), np.nan_to_num(np.abs(h[2:] - h[:-2]))
    return np.unique(np.r_[s[1:][d > mez], s[1:-1][d2 > mez + .08]])


class Chuze:
    def __init__(self, plochy, body_prekazek):
        self.T, self.D, self.G = PovrchTin(), [p[0] for p in plochy], np.array([p[2] for p in plochy], object)
        self.t, self.B = STRtree(self.G), body_prekazek
        K = np.fromfile(W + "kolize.bin", "<i4").reshape(6, -1).T / 50.
        self.K, self.kt = K, STRtree(shapely.linestrings(K[:, :4].reshape(-1, 2, 2)))

    def vsechny_skoky(self, L, meze):
        """Pro každou osu staničení, kde výška mezi body po 10 cm skočí; všechny osy najednou."""
        B = [body(l) for l in L]
        n = np.r_[0, np.cumsum([len(b[0]) for b in B])]
        P = np.concatenate([b[1] for b in B])
        h = self.T.vyska(P[:, 0], P[:, 1])
        return [skok(B[k][0], h[n[k]:n[k + 1]], meze[k]) for k in range(len(L))]

    def skoky(self, l, mez=SKOK):
        s, P = body(l)
        return skok(s, self.T.vyska(P[:, 0], P[:, 1]), mez)

    def mrizka(self, l, okoli):
        x0, z0, x1, z1 = l.buffer(okoli).bounds
        X, Z = np.arange(x0, x1 + KROK, KROK), np.arange(z0, z1 + KROK, KROK)
        x, z = (a.ravel() for a in np.meshgrid(X, Z))
        pt = shapely.points(x, z)
        blizko = shapely.dwithin(pt, l, okoli)
        h = np.full(len(x), np.nan)
        h[blizko] = self.T.vyska(x[blizko], z[blizko])
        c = np.full(len(x), 2.2)
        i, j = self.t.query(pt[blizko], predicate="intersects")
        m = np.flatnonzero(blizko)[i]
        druh = np.array([CENA.get(self.D[q], np.inf if self.D[q] in ZAVRENO else 2.) for q in range(len(self.D))]) if not hasattr(self, "druh") else self.druh
        self.druh = druh
        c[m] = druh[j]
        q = np.flatnonzero(blizko & np.isfinite(h))
        i, j = self.kt.query(pt[q], predicate="dwithin", distance=.34)
        v = (self.K[j, 4] < h[q[i]] + 1.7) & (self.K[j, 5] > h[q[i]] + .45)
        c[q[i[v]]] = np.inf
        if len(self.B):
            u = self.B[(self.B[:, 0] > x0) & (self.B[:, 0] < x1) & (self.B[:, 1] > z0) & (self.B[:, 1] < z1)]
            for p in u:
                c[np.hypot(x - p[0], z - p[1]) < .55] = np.inf
        c[~np.isfinite(h)] = np.inf
        c = c * (1 + .12 * shapely.distance(pt, l))
        return X, Z, h.reshape(len(Z), len(X)), c.reshape(len(Z), len(X))

    def trasa(self, l, a, b, okoli):
        """Nejkratší schůdná cesta mezi staničeními a, b osy l; None, když není."""
        vyr = shapely.ops.substring(l, a, b)
        X, Z, h, c = self.mrizka(vyr, okoli)
        n, w = h.shape
        idx = np.arange(n * w).reshape(n, w)
        I, J, V = [], [], []
        for dj, di in ((0, 1), (1, 0), (1, 1), (1, -1)):
            p = (slice(0, n - dj), slice(max(0, -di), w - max(0, di)))
            q = (slice(dj, n), slice(max(0, di), w + min(0, di)))
            r = np.hypot(dj, di)
            with np.errstate(invalid="ignore"):
                ok = np.isfinite(c[p]) & np.isfinite(c[q]) & (np.abs(h[p] - h[q]) < STOUPANI * r)
            I.append(idx[p][ok]), J.append(idx[q][ok]), V.append((KROK * r * (c[p] + c[q]) / 2)[ok])
        A = coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), shape=(n * w, n * w)).tocsr()

        def kandidati(s):
            """Schůdné čtverce u osy ve staničení s; konec cesty se smí posunout dál než místo uprostřed."""
            p = np.asarray(l.interpolate(s).coords[0])
            d = np.hypot(X[None, :] - p[0], Z[:, None] - p[1])
            d[~np.isfinite(c)] = np.inf
            m = np.flatnonzero(d.ravel() < (1.6 if s <= 0 or s >= l.length else .45))
            return m, d.ravel()[m]
        (u, du), (v, dv) = kandidati(a), kandidati(b)
        if not len(u) or not len(v):
            return None
        A = coo_matrix((np.r_[A.tocoo().data, 3 * du + .01], (np.r_[A.tocoo().row, np.full(len(u), n * w)], np.r_[A.tocoo().col, u])), shape=(n * w + 1, n * w + 1)).tocsr()
        d, pr = dijkstra(A, directed=False, indices=n * w, return_predecessors=True)
        k = int(np.argmin(d[v] + 3 * dv))
        if not np.isfinite(d[v[k]]):
            return None
        o = [int(v[k])]
        while pr[o[-1]] != n * w:
            o.append(int(pr[o[-1]]))
        o = np.array(o[::-1])
        Q = np.c_[X[o % w], Z[o // w]]
        for _ in range(3):                               # uhladit schody čtverců
            Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
        return Q

    def oprav(self, l, S, mez=SKOK):
        """(nová osa, zbývající skoky) podle nalezených skoků S."""
        useky = []
        for s in S:                                      # blízká místa dohromady
            if useky and s - useky[-1][1] < 2 * PRESAH:
                useky[-1][1] = s
            else:
                useky.append([s, s])
        body_, zb = [], []
        kon = 0.
        for a, b in useky:
            nej = None
            for okoli in OKOLI:
                for pre in (PRESAH / 3, PRESAH, 2 * PRESAH):
                    u, v = max(kon, a - pre), min(l.length, b + pre)
                    Q = self.trasa(l, u, v, okoli)
                    if Q is None or len(Q) < 2:
                        continue
                    if u > 0:
                        Q = np.r_[[l.interpolate(u).coords[0]], Q[1:]]
                    q = LineString(Q).simplify(.08)
                    if not len(self.skoky(q, mez)) and q.length < 2.2 * (v - u) + 6:
                        nej = u, v, q
                        break
                if nej:
                    break
            if nej is None:
                zb.append((a, b))
                continue
            u, v, q = nej
            if u > kon:
                body_ += [c for c in shapely.ops.substring(l, kon, u).coords]
            body_ += list(q.coords)
            kon = v
        if kon < l.length:
            body_ += [c for c in shapely.ops.substring(l, kon, l.length).coords]
        P = np.array(body_)
        P = P[np.r_[True, np.hypot(*np.diff(P, axis=0).T) > .12]]
        return (LineString(P) if len(P) > 1 else l), zb


def oprav(S, plochy, prekazky):
    """Projde hrany sítě chodců (kromě ulic a hran s vlastní výškou) a opraví osy; vrátí počet a místa, kde schůdná trasa není."""
    C, n, zb = Chuze(plochy, prekazky), 0, []
    K = [i for i, e in enumerate(S["pe"]) if e[2] != 2 and len(e) < 6 and len(e[3]) > 1]
    for kolo in range(2):                                # ve druhém kole hrany, kterým se posunul konec
        L = [LineString([(x, -z) for x, z in S["pe"][i][3]]) for i in K]
        M = [1. if S["pe"][i][2] == 1 else SKOK for i in K]      # pod stupni leží síť povrchu níž
        K2, zb = set(), []
        for i, l, s, m in zip(K, L, C.vsechny_skoky(L, M), M):
            if not len(s) or l.length < .5:
                continue
            e = S["pe"][i]
            q, z = C.oprav(l, s, m)
            if z:
                zb.append((i, e[2], [round(v, 1) for v in l.interpolate(z[0][0]).coords[0]], round(l.length, 1)))
            if q.equals(l):
                continue
            n += 1
            c = [[round(float(x), 2), round(float(-y), 2)] for x, y in q.coords]
            for u, k in ((e[0], 0), (e[1], -1)):
                p = S["pn"][u]
                if np.hypot(c[k][0] - p[0], c[k][1] - p[1]) > .3:      # uzel stál na zdi nebo pod ní: posune se i ostatním cestám
                    p[0], p[1] = c[k]
                    for j, f in enumerate(S["pe"]):
                        for w, r in ((f[0], 0), (f[1], -1)):
                            if w == u and j != i:
                                f[3][r] = list(c[k])
                                K2.add(j)
                else:
                    c[k] = [p[0], p[1]]
            e[3] = c
            K2.add(i)
        K = [i for i in sorted(K2) if S["pe"][i][2] != 2 and len(S["pe"][i]) < 6]
        if not K:
            break
    return n, zb


def main():
    import json

    from spolecne import vystup
    S = json.load(open(W + "site.json", encoding="utf-8"))
    n, zb = oprav(S, vystup("plochy.pkl"), np.zeros((0, 2)))
    print("cest s novou osou", n, "bez schůdné trasy", len(zb))
    for z in zb:
        print("  ", z)


if __name__ == "__main__":
    sys.exit(main())
