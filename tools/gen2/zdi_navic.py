"""Opěrné zdi, které technická mapa nevede jako zeď: zaměřená hrana, za kterou výškopis skočí o metr a víc.

Metrový výškopis zeď rozmaže do svahu dva až tři metry širokého a dlažba pak na nástupišti leze po stěně. Kde takový skok leží přímo na zaměřené
čáře (hrana chodníku, komunikace, hranice z dokumentace stavby), je to zeď: čára se přidá do zdi.pkl a tin.py na ní výšky rozdělí.
Pustit po plochy.py (ten zdi.pkl zapíše znovu) a teren_dnes.py. Opakované spuštění dřívější doplněk nahradí. Výstup: zdi.pkl, zdi_navic.pkl.
"""
import os
import sys

import numpy as np
import shapely
import shapely.ops
from scipy.ndimage import map_coordinates
from shapely import STRtree

from plochy import cary
from spolecne import DATA, OUT, T, X0, Z0, uloz, vystup

HRANY = {71800, 81800, 71810, 81810}                     # hrany komunikací a chodníků; katastrální čáry vedou i strání
TVRDE = ("vozovka", "chodnik", "parkoviste", "zpevnena", "trat", "hriste", "stavba", "dum")
AX, AZ = -2304., -1792.
KROK = .5                                                # vzorek podél čáry
SKOK, SKLON, DELKA, STRAN = 1.25, .85, 3.5, .7           # nejmenší rozdíl výšek, sklon rozmazané zdi, délka zdi, největší podíl převýšení mimo ni


def rozdily(P, N, H):
    """Výškový rozdíl přes čáru, sklon na ní, posun největšího sklonu od čáry a podíl převýšení dál od čáry (stráň stoupá i tam, zeď ne)."""
    t = np.linspace(-3, 3, 13)
    q = P[:, None] + N[:, None] * t[None, :, None]
    h = map_coordinates(H, [(q[..., 1] - AZ - .5).ravel(), (q[..., 0] - AX - .5).ravel()], order=1, mode="nearest").reshape(len(P), -1)
    r, s = h[:, 9] - h[:, 3], np.abs(np.diff(h[:, 3:10], axis=1)) / .5
    return r, s.max(1), np.abs((t[3:9] + .25)[s.argmax(1)]), (np.abs(h[:, 12] - h[:, 9]) + np.abs(h[:, 3] - h[:, 0])) / np.maximum(np.abs(r), .1)


def useky(m, nejmin, mezera=2):
    """Souvislé úseky pravdivých hodnot; díry do dvou vzorků se zacelí."""
    o, a, k = [], None, 0
    for i, v in enumerate([*m, *[False] * (mezera + 1)]):
        if v:
            a, k = (i if a is None else a), i
        elif a is not None and i - k > mezera:
            if k - a >= nejmin:
                o.append((a, k))
            a = None
    return o


def prekazky():
    """Kde se zeď nehledá: domy, schodiště a podesty, mostovky, zářezy podchodů, dvory na garážích (stěny tam dělají jiné části)."""
    R = vystup("uzly/reseni.pkl")
    return np.array([p for k, _, p in vystup("plochy.pkl") if k == "dum"] + [r["obrys"] for r in R["ramena"]] + [g for g, _ in R["podesty"]]
                    + [m["mostovka"] for m in R["mosty"]] + [z["g"] for z in R["zaplaty"]], object)


def najdi(H, D, tr, zdi, mimo, auta):
    """H = výškopis 1 m, D = dnešní povrch 0,5 m i s korunami, tr = rastr druhů povrchu 0,5 m z minulého běhu (trida.npy)"""
    L, K = cary(HRANY)
    kody = [T[k] + 1 for k in TVRDE]
    tz, tm = STRtree(zdi), STRtree(mimo)
    ta = STRtree([shapely.Point(*a[:2]).buffer(1.) for a in auta])
    U = []
    for l in shapely.get_parts(shapely.line_merge(shapely.union_all(L, grid_size=.01))):
        if l.length < DELKA:
            continue
        n = int(l.length / KROK)
        s = (np.arange(n) + .5) * l.length / n
        P = shapely.get_coordinates(shapely.line_interpolate_point(l, s))
        Q = shapely.get_coordinates(shapely.line_interpolate_point(l, np.clip(s + .4, 0, l.length))) - shapely.get_coordinates(shapely.line_interpolate_point(l, np.clip(s - .4, 0, l.length)))
        d = Q / np.maximum(np.hypot(*Q.T), 1e-6)[:, None]
        r, sk, pos, dal = rozdily(P, np.c_[-d[:, 1], d[:, 0]], H)
        jiste = (np.abs(r) > SKOK) & (sk > SKLON) & (pos < 1.1) & (dal < STRAN)
        if jiste.sum() * KROK < DELKA:
            continue
        m = np.c_[-d[:, 1], d[:, 0]] * 1.
        tv = np.array([np.isin(tr[np.clip(((q[:, 1] - Z0) * 2).astype(int), 0, tr.shape[0] - 1), np.clip(((q[:, 0] - X0) * 2).astype(int), 0, tr.shape[1] - 1)], kody) for q in (P + m, P - m)]).any(0)
        ok = (np.abs(r) > .55) & (sk > .45) & (pos < 1.4) & tv              # zeď u rampy klesá k nule: od jistého kusu se jde, dokud nějaký skok je
        g = shapely.points(P)
        nad = P + m * 1.5 * np.sign(r)[:, None]          # lesní cesta zaříznutá do stráně není zeď, dokud není kolmá
        les = tr[np.clip(((nad[:, 1] - Z0) * 2).astype(int), 0, tr.shape[0] - 1), np.clip(((nad[:, 0] - X0) * 2).astype(int), 0, tr.shape[1] - 1)] == T["les"] + 1
        jiste &= ~les | (sk > 1.8)
        jiste[np.unique(tz.query(g, predicate="dwithin", distance=2.4)[0])] = False      # skok patří zdi, kterou mapa vede vedle
        ok[np.unique(ta.query(g, predicate="within")[0])] = False       # přes auto zeď nevede
        ok[np.unique(tz.query(g, predicate="dwithin", distance=1.2)[0])] = False
        ok[np.unique(tm.query(g, predicate="dwithin", distance=1.)[0])] = False
        for a, b in useky(ok, int(DELKA / KROK)):
            if (jiste & ok)[a:b + 1].sum() * KROK >= DELKA and np.sign(r[a:b + 1]).sum() in (b + 1 - a, a - b - 1):
                q = P[a:b + 1, None] + m[a:b + 1, None] * np.array([-2., 2.])[None, :, None]
                p = map_coordinates(D, [((q[..., 1] - AZ) * 2 - .5).ravel(), ((q[..., 0] - AX) * 2 - .5).ravel()], order=1, mode="nearest").reshape(-1, 2)
                if np.median((p[:, 1] - p[:, 0]) / r[a:b + 1]) < .4:         # dnešní povrch žádný skok nemá: výškopis je ze stavby
                    continue
                U.append((float(np.abs(r[a:b + 1]).mean() * (b - a) - 4 * pos[a:b + 1].mean()), shapely.ops.substring(l, a * KROK, min(l.length, (b + 1) * KROK)), float(np.median(np.abs(r[a:b + 1])))))
    U.sort(key=lambda q: -q[0])
    out = []
    for _, l, r in U:                                    # dvě čáry vedle sebe (líc a rub zdi): zůstane ta s větším skokem
        if out:
            l = shapely.difference(l, shapely.union_all([o.buffer(1.6) for o, _ in out if o.distance(l) < 1.6] or [shapely.Point(1e6, 1e6)]))
        out += [(p, r) for p in shapely.get_parts(l) if p.geom_type == "LineString" and p.length > DELKA]
    return navaz([p for p, _ in out], [r for _, r in out], zdi)


def navaz(L, r, zdi, dosah=4.):
    """Konec nové zdi se dotáhne ke konci nejbližší jiné: mezera by zůstala rozmazaným kuželem."""
    for i, l in enumerate(L):
        for k in (0, -1):
            c = shapely.get_coordinates(L[i])
            p, d = shapely.Point(c[k]), c[k] - c[1 if k == 0 else -2]
            J = [q for j, q in enumerate(L) if j != i and q.dwithin(p, dosah)] + [zdi[j] for j in STRtree(zdi).query(p, predicate="dwithin", distance=dosah)]
            K = [np.asarray(e) for q in J for e in (q.coords[0], q.coords[-1])] + [np.asarray(q.interpolate(q.project(p)).coords[0]) for q in J]
            K = [e for e in K if .05 < np.hypot(*(e - c[k])) < dosah and (e - c[k]) @ d > .3 * np.hypot(*(e - c[k])) * np.hypot(*d)]
            if K:
                e = min(K, key=lambda e: np.hypot(*(e - c[k])))
                L[i] = shapely.LineString(np.vstack([e, c]) if k == 0 else np.vstack([c, e]))
    return list(zip(L, r))


def main():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))      # reseni.pkl nese i třídy z tools/uzly
    dopl = {l.wkb for l, _ in vystup("zdi_navic.pkl")} if os.path.exists(OUT + "zdi_navic.pkl") else set()
    Z = [(k, l) for k, l in vystup("zdi.pkl") if l.wkb not in dopl]
    N = najdi(np.load(OUT + "dmr_dnes.npy"), np.load(DATA + "vysky_dmp_05m.npy", mmap_mode="r"), np.load(OUT + "trida.npy", mmap_mode="r"), np.array([l for _, l in Z], object), prekazky(), np.load(OUT + "auta5.npy"))
    uloz("zdi_navic.pkl", N)
    uloz("zdi.pkl", Z + [("opera", l) for l, _ in N])
    print("zdí z mapy", len(Z), "doplněno", len(N), "%.0f m" % sum(l.length for l, _ in N))
    for l, r in sorted(N, key=lambda q: -q[0].length * q[1])[:40]:
        c = l.interpolate(.5, normalized=True)
        print("  %.0f, %.0f  délka %.0f m, výška %.1f m" % (c.x, c.y, l.length, r))


if __name__ == "__main__":
    sys.exit(main())
