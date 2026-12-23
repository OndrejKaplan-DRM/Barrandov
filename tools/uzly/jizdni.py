"""Osy účelových cest a obytných ulic srovnané se skutečným povrchem.

Osa z mapy bývá o jeden až čtyři metry vedle: auto by jelo krajem haly nebo po trávníku. Každá osa se posune do strany tak, aby obě kola
stála na zpevněném povrchu (dynamické programování: posun po půlmetrech, nejvýš 25 cm na metr, konce v křižovatkách drží). Kde ani v dosahu
čtyř metrů žádný povrch není, a přitom se tam jezdí, chybí na plánu kus cesty: položí se pás široký 3,2 m.

pridej(S) → mozaika s doplněnými pásy; srovnej(S) → {číslo hrany v site0.json: posunuté body (x, z) po 2 m} a pásy; do_site(S, plochy) zapíše
posunuté osy do sítě (site.py).
"""
import json
import os
import sys

import numpy as np
import shapely
from shapely import LineString, STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen2"))
from spolecne import OUT, X0, X1, Z0, Z1  # noqa: E402

ZPEVNENE = ("vozovka", "parkoviste", "zpevnena", "trat", "zeleznice")
CENA = dict(chodnik=.35, stavba=.3, mlat=.4, hlina=.5, dum=4., voda=4., schody=3., hriste=2.)      # ostatní (tráva, les, pole) 1
KROK, POSUN, DOSAH, SIRE = 2., .5, 4., 1.6
NEJDELSI, U_DOMU = 26., 60.                              # delší souvislý úsek bez povrchu už není mezera v plánu, ale pěšina; ledaže osa vede krajem domu


def hrany(vse=False):
    """Hrany, po kterých jezdí auta a které nejsou mostem ani tunelem: [(číslo, body (x, z))] do třídy obytné ulice; vse = jen seznam všech hran."""
    with open(OUT + "site0.json", encoding="utf-8") as f:
        E = json.load(f)["edges"]
    out = []
    if vse:
        return E, out
    for i, e in enumerate(E):
        q = np.array([[p[0], -p[1]] for p in e[7]], float)
        if e[2] < 3 and not e[10] and len(q) > 1 and ((q[:, 0] > X0 + 12) & (q[:, 0] < X1 - 12) & (q[:, 1] > Z0 + 12) & (q[:, 1] < Z1 - 12)).all():
            out.append((i, q))
    return E, out


def rovnomerne(q):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    n = max(2, int(round(s[-1] / KROK)) + 1)
    u = np.linspace(0, s[-1], n)
    c = np.c_[np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])]
    t = np.gradient(c, axis=0)
    t /= np.maximum(np.hypot(*t.T)[:, None], 1e-9)
    return c, np.c_[-t[:, 1], t[:, 0]], u


def cesta(C, volne):
    """Nejlevnější posloupnost posunů: C (n, m) cena posunu v bodě; volné konce smějí začít kdekoli, ostatní v nule."""
    n, m = C.shape
    o = m // 2
    A = np.full((n, m), 1e9)
    A[0] = np.where((np.arange(m) == o) | volne[0], C[0], 1e9)
    zp = np.zeros((n, m), int)
    for i in range(1, n):
        W = np.stack([np.r_[1e9, A[i - 1][:-1]] + .25, A[i - 1], np.r_[A[i - 1][1:], 1e9] + .25])
        k = W.argmin(0)
        A[i], zp[i] = W.min(0) + C[i], np.arange(m) + k - 1
    j = int(A[-1].argmin()) if volne[1] else o
    out = [j]
    for i in range(n - 1, 0, -1):
        out.append(int(zp[i][out[-1]]))
    return np.array(out[::-1]) - o


def srovnej(S):
    E, H = hrany()
    G, D = np.array([s[2] for s in S], object), [s[0] for s in S]
    cena = np.array([0. if d in ZPEVNENE else CENA.get(d, 1.) for d in D])
    T = STRtree(G)
    st = {}
    for e in E:
        for u in (e[0], e[1]):
            st[u] = st.get(u, 0) + 1
    R = [rovnomerne(q) for _, q in H]
    d = np.arange(-DOSAH - 1, DOSAH + 1.01, POSUN)       # příčný řez cenou; kola jsou 1 m od osy
    B = np.concatenate([(c[:, None] + n[:, None] * d[None, :, None]).reshape(-1, 2) for c, n, _ in R])
    i, j = T.query(shapely.points(B))
    V = np.full(len(B), 1.)
    r = np.argsort(j, kind="stable")                     # po plochách: připravený polygon odpoví na tisíce bodů najednou
    i, j = i[r], j[r]
    for a, b in zip(z := np.flatnonzero(np.r_[True, np.diff(j) != 0]), np.r_[z[1:], len(j)]):
        g = G[j[a]]
        shapely.prepare(g)
        u = i[a:b]
        V[u[shapely.contains_xy(g, B[u, 0], B[u, 1])]] = cena[j[a]]
    m = int(round(1 / POSUN))
    osy, pasy, a = {}, [], 0
    for (k, q), (c, n, u) in zip(H, R):
        v = V[a:a + len(c) * len(d)].reshape(len(c), len(d))
        a += v.size
        kola = v[:, :-2 * m] + v[:, 2 * m:] + .5 * v[:, m:-m]
        o = d[m:-m]
        p = cesta(kola + .10 * np.abs(o), (st[E[k][0]] < 2, st[E[k][1]] < 2)) * POSUN if len(c) > 3 else np.zeros(len(c))
        if len(p) > 4:
            p = np.r_[p[0], (p[:-2] + 2 * p[1:-1] + p[2:]) / 4, p[-1]]
        c2 = c + n * p[:, None]
        if np.abs(p).max() > .2:
            osy[k] = c2
        # úseky bez povrchu
        stred = v[np.arange(len(c)), np.clip(np.round((p + DOSAH + 1) / POSUN).astype(int), 0, len(d) - 1)]
        holo = np.r_[0, (stred >= .5) & (stred < 2), 0].astype(int)
        for x, y in zip(np.flatnonzero(np.diff(holo) == 1), np.flatnonzero(np.diff(holo) == -1)):
            delka = (y - x) * KROK
            u_domu = (v[x:y, len(d) // 2] == CENA["dum"]).mean() > .4
            if delka <= (U_DOMU if u_domu else NEJDELSI) and (x > 0 or y < len(c)) and holo.sum() < .55 * len(c):
                pasy.append(LineString(c2[max(0, x - 1):y + 1]).buffer(SIRE, cap_style="flat") if y - x + (x > 0) > 1 or y < len(c) else None)
    return osy, [g for g in pasy if g is not None and not g.is_empty]


def pridej(S):
    from rucne_plochy import poloz
    osy_, pasy = srovnej(S)
    # dvůr nebo plocha pod přístřeškem, kterou technická mapa vede jako stavbu, ale jezdí se po ní
    _, H = hrany()
    L = STRtree([LineString(osy_.get(i, q)) for i, q in H])
    out, zmen = [], 0
    for d, k, p in S:
        if d == "stavba" and p.area > 40 and len(j := L.query(p, predicate="intersects")) and shapely.length(shapely.intersection(L.geometries[j], p)).sum() > 8:
            d, k, zmen = "zpevnena", 1003, zmen + 1
        out.append((d, k, p))
    if pasy:
        U = shapely.union_all(pasy)
        # pás se klade jen na zeleň; chodník, vozovka a domy zůstávají
        t = STRtree(np.array([s[2] for s in out], object))
        zel = [out[i][2] for i in t.query(U, predicate="intersects") if out[i][0] in ("trava", "les", "pole", "hlina", "krovi")]
        U = shapely.intersection(U, shapely.union_all(zel).buffer(.02)) if zel else shapely.Polygon()
        U = shapely.union_all([g for g in shapely.get_parts(U) if g.area > 1.5])
        if not U.is_empty:
            out = poloz(out, "zpevnena", 1003, U)
    pridej.zprava = "os posunuto %d, doplněno %d pásů (%.0f m2), staveb na zpevněnou plochu %d" % (len(osy_), len(pasy), 0 if not pasy or U.is_empty else U.area, zmen)
    return out


def do_site(S, plochy):
    """Posunuté osy do sítě ulic: body po 6 m s výškou z původní osy, polohy přechodů podle nové délky."""
    osy_, _ = srovnej(plochy)
    for i, c in osy_.items():
        e = S["edges"][i]
        q = np.array([[p[0], -p[1], p[2]] for p in e[7]], float)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]
        t = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
        k = np.unique(np.r_[np.arange(0, len(c), 3), len(c) - 1])
        y = np.interp(np.linspace(0, s[-1], len(c))[k], s, q[:, 2])
        e[7] = [[round(float(a), 1), round(float(-b), 1), round(float(h), 1)] for (a, b), h in zip(c[k], y)]
        e[8] = [round(v * float(t[-1] / max(s[-1], .1)), 1) for v in e[8]]
    return len(osy_)
