"""Žebrové přístřešky zastávek Chaplinovo náměstí a K Barrandovu: žebra tvaru C, sklo, sokl s lavičkami a průchody k patám schodišť.

Schodiště v zářezu ústí za přístřeškem (stanice_tvary.SCHODY); kde na něj navazuje nástupiště, nesmí stát sokl, výplň ani lavička. Volá stanice_foto.Stanice.vse().
"""
import numpy as np

from stanice_barvy import BARVA, MODRA, PANEL, RUZOVA, ZULA, hladce, plocha_ocel
from stanice_tvary import CH, KB, VYSKA
from stavby_zaklad import G, prekazka, zblizka

# přístřešky: (strana, od, do, zadní pata e, přední hrana e)
ZEBRA = {CH: [(1, 2361., 2409., 4.62, 1.75), (1, 2339.5, 2353., 4.35, 1.75), (-1, 2339.5, 2353.5, -8.95, -5.75), (-1, 2360.5, 2409., -8.95, -5.75)],
         KB: [(1, 2786.2, 2815.8, 5.3, 2.05), (1, 2823.6, 2855., 5.3, 2.05), (-1, 2786.2, 2815.8, -8.45, -5.35), (-1, 2823.6, 2855., -8.45, -5.35)]}
# průchody zadní stěnou ke schodům: (strana, od, do)
OTVORY = {CH: [(1, 2339.7, 2341.8), (1, 2374.45, 2377.8)],
          KB: [(-1, 2800.55, 2803.9), (-1, 2835.35, 2838.75), (1, 2800.45, 2803.95), (1, 2835.35, 2838.75)]}
PRUCHOD = 2.3                                            # do jaké výšky je v průchodu volno


def otvory(st, strana, a, b):
    """Průchody [(od, do)] v zadní stěně přístřešku a–b."""
    return [(u, v) for q, u, v in OTVORY[st] if q == strana and u < b and v > a]


def lavicky(a, b, otv):
    """Staničení laviček: po 6,2 m, mimo průchody."""
    return [v for v in np.arange(a + 3.2, b - 2, 6.2) if all(v < p - 1.5 or v > q + 1.5 for p, q in otv)]


def deleni(S, otv):
    """Dělení S doplněné o kraje průchodů a maska úseků, kde stěna stojí."""
    X = np.unique(np.r_[S, [np.clip(x, S[0], S[-1]) for o in otv for x in o]])
    X = X[np.r_[True, np.diff(X) > .02]]
    m = (X[:-1] + X[1:]) / 2
    return X, np.array([not any(u < v < w for u, w in otv) for v in m])


def zebra(self, st, strana, a, b, zad, pred):
    """Žebra tvaru C po 2 m, mezi nimi sklo, vpředu tlustá trubka; vzadu žulový sokl a lavičky."""
    T, D, sm, otv = self.T, abs(zad - pred), (-1. if strana > 0 else 1.), otvory(st, strana, a, b)
    x = D / 3.0
    K = hladce([(0., .42), (-.20, 1.05), (-.17, 1.75), (.16, 2.45), (.74 * x, 2.92), (1.5 * x, 3.10), (2.3 * x, 3.06), (D, 2.93), (D + .30, 2.98)], 3)
    n = max(2, int(round((b - a) / 2.)))
    S = np.linspace(a, b, n + 1)
    Q = np.array([T.bod(np.full(len(K), v), zad + sm * K[:, 0], K[:, 1] + VYSKA) for v in S])
    G.b(BARVA[st], "kov")
    sire = np.interp(np.arange(len(K)), [0, 6, 15, len(K) - 1], [.17, .15, .13, .05])
    roof, nad = np.flatnonzero(K[:, 1] > 2.3)[0], np.flatnonzero(K[:, 1] > PRUCHOD)[0]
    for v, q in zip(S, Q):
        i = nad if any(u < v < w for u, w in otv) else 0         # žebro nad průchodem začíná až nad hlavou
        plocha_ocel(q[i:], self.smer(v), sire[i:], .085)
    k = np.gradient(K, axis=0)                           # sklo leží na žebrech zvenku, zdola jsou žebra vidět celá
    k = np.c_[-k[:, 1], k[:, 0]] / np.linalg.norm(k, axis=1, keepdims=True)
    k *= np.sign(((K - [D / 2, 1.3]) * k).sum(1, keepdims=True))
    K2 = K + k * (sire[:, None] / 2 + .02)
    X, stena = deleni(S, otv)
    Q2 = np.array([T.bod(np.full(len(K), v), zad + sm * K2[:, 0], K2[:, 1] + VYSKA) for v in X])
    sk = [(roof, len(K) - 4, (126, 134, 142) if st == CH else (120, 160, 180), "plexi", slice(None))]
    if st == CH:
        sk.append((int(np.flatnonzero(K[:, 1] > 1.0)[0]), roof, (176, 184, 186), "sklo", stena))
    for i0, i1, barva, druh, kde in sk:
        G.b(barva, druh)
        for i in range(i0, i1):
            G.ctyrky(Q2[:-1, i][kde], Q2[1:, i][kde], Q2[1:, i + 1][kde], Q2[:-1, i + 1][kde])
    G.b(BARVA[st], "kov")
    for i in (roof, (roof + len(K)) // 2, len(K) - 4):
        G.trubka(Q[:, i], .03, 6)
    for u, v in otv:                                     # sloupky po stranách průchodu
        for w in (u, v):
            if a + .3 < w < b - .3:
                plocha_ocel(T.bod(np.full(nad + 1, w), zad + sm * K[:nad + 1, 0], K[:nad + 1, 1] + VYSKA), self.smer(w), sire[:nad + 1] * .7, .06)
    G.b(RUZOVA if st == CH else MODRA, "kov").trubka(np.r_[T.bod(np.array([a - .5]), pred, 2.93 + VYSKA - .02), Q[:, -4] - [0, .02, 0], T.bod(np.array([b + .5]), pred, 2.93 + VYSKA - .02)], .115, 10)
    with zblizka():
        G.b((255, 246, 226), "svitidlo")
        for v in np.arange(a + 2, b - 1, 4.):
            G.kvadr(T.bod(v, pred - sm * .22, 2.86 + VYSKA), self.smer(v)[[0, 2]], 1.25, .05, .10, dno=True)
    z0, z1, h = zad - sm * .10, zad + sm * .22, VYSKA + .44
    g = lambda y: zad + sm * np.interp(y, K[:12, 1], K[:12, 0]) + sm * .02
    kraje = np.flatnonzero(np.diff(np.r_[False, stena, False].astype(int))).reshape(-1, 2)
    for i, j in kraje:                                   # úseky stěny mezi průchody
        s = np.linspace(X[i], X[j], max(2, int((X[j] - X[i]) / 3)))
        G.b(ZULA, "zula")                                # sokl z leštěné žuly
        self.pas(s, z1, z1, 0., h)
        self.pas(s, z0, z1, h)
        self.pas(s, z0, z0, 0., h)
        for v in s[[0, -1]]:                             # čela soklu
            p = T.bod(np.full(4, v), np.array([z0, z1, z1, z0]), np.array([0., 0., h, h]))
            G.ctyr(*(p if v == s[-1] else p[::-1]))
        P = T.bod(s, zad, 0.)
        prekazka(P[:, [0, 2]], P[:, 1] - .5, P[:, 1] + 2.4)
        if st == KB:                                     # bílé výplně s modrým pruhem za lavičkami
            for h0, h1, bar in ((.46, 1.3, PANEL), (1.3, 1.78, MODRA), (1.78, 2.35, PANEL)):
                G.b(bar, "panel" if bar is PANEL else "hladka")
                self.pas(X[i:j + 1], g(h0), g(h1), h0 + VYSKA, h1 + VYSKA)
    for v in lavicky(a, b, otv):
        self.lavicka(v, zad + sm * .62, sm, BARVA[st] if st == CH else (70, 96, 140), 2.7)
    for v in (a + 5, (a + b) / 2, b - 5) if b - a > 20 else ((a + b) / 2,):
        self.jmenovka(st, v, pred - sm * .8, 2.42 + VYSKA, strana)


def postav(S):
    for st, Z in ZEBRA.items():
        for z in Z:
            zebra(S, st, *z)
