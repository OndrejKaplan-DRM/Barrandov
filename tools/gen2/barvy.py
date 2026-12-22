"""Barvy fasád: šumové vzorky polí → čisté svislé pásy a vodorovné pruhy s několika barvami na dům.

Barva sloupce je medián přes patra (stíny stromů a domů tak vypadnou); odchylka patra se uzná jen u souvislého
obdélníku s jiným odstínem. Výstup barvy.pkl: {dům: ({stěna: index polí}, paleta lineárních barev)}.
"""
import sys
from collections import defaultdict
from multiprocessing import Pool

import numpy as np
from scipy import ndimage

from spolecne import uloz, vystup


def rozdil(a, b, jas=.34, odst=.085):
    d = a - b
    j = d.mean(-1)
    c = np.abs(d - j[..., None]).max(-1)
    return np.maximum(np.abs(j) / jas, c / odst)


def vmed(x, w):
    """Vážený medián po složkách."""
    if len(x) == 0:
        return np.full(3, np.nan)
    o = np.zeros(3)
    for c in range(3):
        i = np.argsort(x[:, c])
        s = np.cumsum(w[i])
        o[c] = x[i[np.searchsorted(s, s[-1] / 2)], c]
    return o


def sloupce(l, v, b):
    """Barva každého svislého pásku pro pás b (0 okenní, 1 parapet), pak spojení do úseků stálé barvy."""
    R, C = l.shape[:2]
    r = np.arange(b, R, 2)
    vys = np.ones(len(r))
    if len(r) > 4:
        vys[-2:] = .15                                   # spodní patra bývají ve stínu keřů
        vys[-1:] = .05
    k = np.full((C, 3), np.nan)
    w = np.zeros(C)
    for x in range(C):
        m = v[r, x] > 0
        if m.any():
            k[x] = vmed(l[r[m], x], v[r[m], x] * vys[m] + 1e-6)
            w[x] = (v[r[m], x] * vys[m]).sum()
    return k, w


def useky1d(k, w, minw):
    """Spojování sousedů podle podobnosti (hladově od nejpodobnějších)."""
    U = [[x, x + 1, (float(k[x][0]), float(k[x][1]), float(k[x][2])), float(w[x])] for x in range(len(k)) if k[x][0] == k[x][0]]
    if not U:
        return []

    def r(p, q):
        a, b = p[2], q[2]
        d0, d1, d2 = a[0] - b[0], a[1] - b[1], a[2] - b[2]
        j = (d0 + d1 + d2) / 3
        v = max(abs(j) / .34, max(abs(d0 - j), abs(d1 - j), abs(d2 - j)) / .085)
        return v * .45 if min(p[1] - p[0], q[1] - q[0]) < minw else v
    d = [r(U[i], U[i + 1]) for i in range(len(U) - 1)]
    while d:
        m = min(d)
        if m > 1:
            break
        i = d.index(m)
        a, b = U[i], U[i + 1]
        s = a[3] + b[3] + 1e-9
        U[i:i + 2] = [[a[0], b[1], tuple((x * a[3] + y * b[3]) / s for x, y in zip(a[2], b[2])), s]]
        del d[i]
        if i > 0:
            d[i - 1] = r(U[i - 1], U[i])
        if i < len(U) - 1:
            d[i] = r(U[i], U[i + 1])
    return [[a, b, np.array(q), s] for a, b, q, s in U]


def stena(r):
    """Pole barev stěny (řádky × pásky × 3, log) bez šumu + váha."""
    p, v = r["pole"], np.where(np.isfinite(r["pole"][..., 0]), r["vaha"], 0)
    l = np.log(np.maximum(np.nan_to_num(p, nan=.1), .015))
    R, C = v.shape
    out = np.full((R, C, 3), np.nan)
    if v.sum() < 30:
        return None
    k, w = sloupce(l, v, 1)
    k0, w0 = sloupce(l, v, 0)
    if not np.isfinite(k[:, 0]).any():
        k, w = k0, w0
    U = useky1d(k, w, 3)
    if not U:
        return None
    x_ = np.full((C, 3), np.nan)
    for a, c, q, s in U:
        x_[a:c] = q
    m = np.isfinite(x_[:, 0])
    if not m.all():                                      # zakrytá místa převezmou barvu nejbližšího pásku
        i = np.flatnonzero(m)
        x_ = x_[i[np.abs(np.arange(C)[:, None] - i[None]).argmin(1)]]
    out[1::2] = x_[None]
    # okenní pás: jinak barevné jen celé meziokenní pilíře s výrazně jiným odstínem
    y_ = x_.copy()
    zn = np.isfinite(k0[:, 0]) & (w0 > 0)
    z = np.flatnonzero(np.diff(np.r_[0, zn.astype(int), 0]))
    for a, c in zip(z[::2], z[1::2]):
        q = vmed(k0[a:c], w0[a:c] + 1e-9)
        if rozdil(q, vmed(x_[a:c], np.ones(c - a))) > 2.1 and w0[a:c].sum() > 60:
            y_[max(0, a - 1):c + 1] = q
    out[0::2] = y_[None]
    # barevné pruhy a pole po patrech: v řádku souvislý úsek s jiným odstínem než má sloupec
    for x in range(R):
        i = np.flatnonzero(v[x] > 6)
        if len(i) < 4:
            continue
        nb = i[np.abs(np.arange(C)[:, None] - i[None]).argmin(1)]
        for a, c, q, s in useky1d(l[x, nb], v[x, nb] + 1., 3):
            if (c - a) * .3 < 1.7 or len(np.intersect1d(i, np.arange(a, c))) < 3:
                continue
            d = q - np.average(out[x, a:c], 0)
            j = d.mean()
            ch = np.abs(d - j).max()
            dole = x >= R - 6
            if ch > (.34 if dole else .17) and not (dole and q[1] > q[0] + .05 and q[1] > q[2]) or abs(j) > .85 and not dole:
                out[x, a:c] = q
    return out


def dum(S):
    O, hl = {}, {}
    for i, r in S.items():
        o = stena(r)
        if o is None:
            continue
        O[i] = o
        x = o.reshape(-1, 3)
        x = x if len(x) < 700 else x[np.random.RandomState(1).choice(len(x), 700, replace=False)]
        s = (rozdil(x[:, None], x[None]) < .7).sum(1)
        k = rozdil(x[s.argmax()], x) < .7
        hl[i] = (x[k].mean(0), r["slunce"], r["vaha"].sum(), k.mean())
    if not O:
        return None
    # namodralý nádech stinných stěn je světlo oblohy, ne omítka: odečíst směr modrá–oranžová podle osluněné stěny, jinak k šedé
    t = np.array([-.50, -.05, .55])
    sl = [h for h in hl.values() if h[1] > .6]
    rc = np.average([h[0] - h[0].mean() for h in sl], 0, [h[2] for h in sl]) if sl else None
    for i in O:
        m, su, v, q = hl[i]
        cv = m - m.mean()
        if su > .6 or cv[2] - cv[0] < .04:
            continue
        cil = rc if rc is not None else np.array([.03, .005, -.035])
        k = float(np.clip((cv - cil) @ t / (t @ t), 0, 1.1))
        if np.abs(cv - k * t).max() > np.abs(cv).max() + .04:
            continue
        if np.abs(cv - k * t - cil).max() < .15 or rc is None and np.abs(cv).max() < .3:
            O[i] = O[i] - k * t
            hl[i] = (m - k * t, su, v, q)
    ref = max(hl.values(), key=lambda t: (.2 + t[1]) * t[2])[0].copy()
    # jas podle většiny stěn (jedna přesvětlená stěna nesmí dům vybělit)
    js = np.array([[h[0].mean(), (.3 + h[1]) * h[2]] for h in hl.values()])
    o_ = np.argsort(js[:, 0])
    ref += js[o_, 0][np.searchsorted(np.cumsum(js[o_, 1]), js[:, 1].sum() / 2)] - ref.mean()
    for i in O:                                          # srovnat osvětlení stěn na nejlépe osvětlenou
        d = ref - hl[i][0]
        j = d.mean()
        c = np.abs(d - j).max()
        if c < .06:
            O[i] = O[i] + (d if abs(j) < .5 else d - j + .5 * np.sign(j))
    # paleta domu
    A = np.concatenate([o.reshape(-1, 3) for o in O.values()])
    u, cn = np.unique(A.round(3), axis=0, return_counts=True)
    G = []
    for q in np.argsort(-cn):
        for g in G:
            if rozdil(u[q], g[0]) < 1.05:
                g[0] = (g[0] * g[1] + u[q] * cn[q]) / (g[1] + cn[q])
                g[1] += cn[q]
                break
        else:
            G.append([u[q], cn[q]])
    G.sort(key=lambda g: -g[1])
    celk = sum(g[1] for g in G)
    H = []
    for g in G:                                          # malé podíly jen tehdy, když jde o výrazný jiný odstín
        blizko = min((rozdil(g[0], h[0]) for h in H), default=9)
        if len(H) < 6 and (g[1] / celk > .05 and blizko > 1.05 or g[1] / celk > .015 and blizko > 2.2) or not H:
            H.append(g)
    P = np.array([g[0] for g in H])
    return {i: rozdil(o[:, :, None], P[None, None]).argmin(-1).astype(np.uint8) for i, o in O.items()}, np.exp(P)


def jeden(a):
    return a[0], dum(a[1])


def main():
    R = vystup("fasady3.pkl")
    D = defaultdict(dict)
    for (b, i), r in R.items():
        D[b][i] = r
    V, n = {}, []
    with Pool(2) as p:
        for b, q in p.imap_unordered(jeden, list(D.items()), chunksize=4):
            if q:
                V[b] = q
                n.append(len(q[1]))
    uloz("barvy.pkl", V)
    print("domů", len(V), "barev na dům", np.bincount(n))


if __name__ == "__main__":
    sys.exit(main())
