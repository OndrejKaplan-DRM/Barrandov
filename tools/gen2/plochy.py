"""Technická mapa → čistá rovinná mozaika ploch: společné hranice, vyhlazené oblouky, bez třísek a děr.

Plochy technické mapy samy nestačí: jeden polygon „chodník“ (702) často zahrnuje i ulici s parkovištěm a obrubníky jsou jen v liniích.
Zaměřené hrany komunikací a chodníků (71800, 81800, letecké snímky 99810, pomocné 99812) proto plochy dál dělí; co na dílku opravdu je,
rozhodne druhy.py podle snímků a sítě ulic. Výstup plochy_tm.pkl: seznam (třída, kód, polygon v souřadnicích scény x, z, číslo původní plochy).
"""
import sys
import time

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import Polygon, box

from spolecne import KOD, X0, X1, Z0, Z1, nacti, scena, uloz

ZDI = {61422: "opera", 71422: "opera", 81422: "opera", 76420: "opera", 71420: "opera", 61210: "zed", 71210: "zed", 81210: "zed", 91210: "zed"}

DELI = {71800, 81800, 99810, 99812}                       # hrany komunikací, chodníků a cest, obrysy z leteckých snímků

t0 = time.time()
OKRAJ = 24.0
RAM = box(X0 - OKRAJ, Z0 - OKRAJ, X1 + OKRAJ, Z1 + OKRAJ)


def polygony():
    P, K = [], []
    for f in nacti("dtm/plochy.pkl"):
        r = [scena(q) for q in (f["geometry"].get("rings") or []) if len(q) > 3]
        if not r:
            continue
        a = np.concatenate(r)
        if a[:, 0].max() < X0 - OKRAJ or a[:, 0].min() > X1 + OKRAJ or a[:, 1].max() < Z0 - OKRAJ or a[:, 1].min() > Z1 + OKRAJ:
            continue
        # ArcGIS: vnější kruhy po směru, díry proti směru; po otočení osy N je to obráceně
        s = [0.5 * np.sum(q[:-1, 0] * q[1:, 1] - q[1:, 0] * q[:-1, 1]) for q in r]
        ven = [q for q, v in zip(r, s) if v > 0]
        dira = [q for q, v in zip(r, s) if v <= 0]
        if not ven:
            ven, dira = dira, []
        for q in ven:
            p = Polygon(q)
            h = [d for d in dira if p.contains(shapely.Point(d[0]))] if dira else []
            p = Polygon(q, h) if h else p
            if not p.is_valid:
                p = shapely.make_valid(p)
            for g in shapely.get_parts(p):
                if g.geom_type == "Polygon" and g.area > 0.02:
                    P.append(g)
                    K.append(f["attributes"]["CTVUK_KOD"])
    return np.array(P, object), np.array(K)


def cary(kody):
    """Linie technické mapy vybraných druhů v oblasti."""
    L, K = [], []
    for f in nacti("dtm/linie.pkl"):
        k = f["attributes"]["CTMTP_KOD"]
        if k not in kody:
            continue
        for q in f["geometry"].get("paths") or []:
            q = scena(q)
            if len(q) > 1 and q[:, 0].max() > X0 and q[:, 0].min() < X1 and q[:, 1].max() > Z0 and q[:, 1].min() < Z1:
                L.append(shapely.LineString(q))
                K.append(k)
    return np.array(L, object), np.array(K)


def dotahni(L, dosah=1.2):
    """Volné konce čar dotáhnout k nejbližší jiné čáře, aby se dílky uzavřely."""
    L = shapely.get_parts(shapely.line_merge(shapely.union_all(L, grid_size=.01)))
    k = np.array([c for g in L for c in (np.asarray(g.coords)[0], np.asarray(g.coords)[-1])])
    m = np.repeat(np.arange(len(L)), 2)
    t = STRtree(L)
    b = shapely.points(k)
    i, j = t.query(b, predicate="dwithin", distance=dosah)
    d = shapely.distance(b[i], L[j])
    st = np.bincount(i[d < .006], minlength=len(k))
    volne = st <= 1
    ok = volne[i] & (j != m[i]) & (d >= .006)
    i, j, d = i[ok], j[ok], d[ok]
    o = np.lexsort((d, i))
    p = o[np.r_[True, np.diff(i[o]) > 0]] if len(o) else o
    q = shapely.line_interpolate_point(L[j[p]], shapely.line_locate_point(L[j[p]], b[i[p]]))
    x = shapely.linestrings(np.stack([k[i[p]], shapely.get_coordinates(q)], 1))
    print("volných konců", int(volne.sum()), "dotaženo", len(x), flush=True)
    return np.concatenate([L, x[shapely.length(x) > .005]])


def vyhlad(c):
    """Lomená čára → oblouky dohladka, skutečné rohy zůstanou ostré."""
    c = np.asarray(c)
    if len(c) < 4:
        return c
    uz = np.allclose(c[0], c[-1])
    d = np.diff(c, axis=0)
    L = np.linalg.norm(d, axis=1)
    a = np.arctan2(d[:, 1], d[:, 0])
    n = len(c)
    ohyb = np.zeros(n)
    t = np.abs((np.diff(a) + np.pi) % (2 * np.pi) - np.pi)
    ohyb[1:-1] = t
    if uz:
        ohyb[0] = ohyb[-1] = abs((a[0] - a[-1] + np.pi) % (2 * np.pi) - np.pi)
    hl = np.zeros(n, bool)
    for i in range(n):
        if not uz and i in (0, n - 1):
            continue
        l0 = L[(i - 1) % (n - 1)]
        l1 = L[i % (n - 1)]
        # oblouk: malý lom a přiměřeně krátké úseky (poloměr = délka / lom)
        if np.radians(1.2) < ohyb[i] < np.radians(32) and min(l0, l1) < 14 and (l0 + l1) / 2 / max(ohyb[i], 1e-3) < 260:
            hl[i] = True
    if not hl.any():
        return c
    out = [c[0]]
    for i in range(n - 1):
        p1, p2 = c[i], c[i + 1]
        l = L[i]
        if l > 0.9 and (hl[i] or hl[i + 1]):
            p0 = c[i - 1] if i > 0 else (c[-2] if uz else p1 - (p2 - p1))
            p3 = c[i + 2] if i + 2 < n else (c[1] if uz else p2 + (p2 - p1))
            e = (p2 - p1) / l
            m1 = e if not hl[i] else (lambda v: v / max(np.linalg.norm(v), 1e-9))((p1 - p0) / max(np.linalg.norm(p1 - p0), 1e-6) * l + (p2 - p1) / l * np.linalg.norm(p1 - p0))
            m2 = e if not hl[i + 1] else (lambda v: v / max(np.linalg.norm(v), 1e-9))((p2 - p1) / l * np.linalg.norm(p3 - p2) + (p3 - p2) / max(np.linalg.norm(p3 - p2), 1e-6) * l)
            k = int(min(10, max(2, np.ceil(l / 1.1))))
            u = np.arange(1, k)[:, None] / k
            q = (2 * u**3 - 3 * u**2 + 1) * p1 + (u**3 - 2 * u**2 + u) * m1 * l + (-2 * u**3 + 3 * u**2) * p2 + (u**3 - u**2) * m2 * l
            out.extend(q)
        out.append(p2)
    return np.array(out)


def main():
    P, K = polygony()
    print("polygonů", len(P), "%.0f s" % (time.time() - t0), flush=True)
    h = shapely.boundary(P)
    ZL, ZK = cary(ZDI)
    ZL = shapely.segmentize(ZL, 40)
    DL, _ = cary(DELI)
    U = shapely.union_all(np.concatenate([dotahni(np.concatenate([h, DL])), ZL, [RAM.boundary]]), grid_size=0.01)
    M = shapely.line_merge(U)
    G = shapely.get_parts(M)
    print("oblouků", len(G), "%.0f s" % (time.time() - t0), flush=True)
    V = [shapely.LineString(vyhlad(shapely.get_coordinates(g))) for g in G]
    # oblouky, které jsou zdmi: stejná čára, jen už vyhlazená spolu s plochami
    stred = shapely.line_interpolate_point(G, .5, normalized=True)
    kraj = shapely.line_interpolate_point(G, .22, normalized=True)
    zt = STRtree(ZL)
    zi, zd = zt.query_nearest(stred, max_distance=.03, return_distance=True, all_matches=False)
    zdi = [(ZDI[int(ZK[b])], V[a]) for a, b in zip(*zi) if shapely.distance(kraj[a], ZL[b]) < .05 or shapely.dwithin(kraj[a], ZL, .05).any()]
    uloz("zdi.pkl", zdi)
    print("zdí", len(zdi), round(sum(z[1].length for z in zdi)), "m", flush=True)
    U = shapely.union_all(np.array(V, object), grid_size=0.005)
    F = shapely.get_parts(shapely.polygonize([U]))
    F = F[shapely.area(F) > 0.01]
    print("ploch", len(F), "%.0f s" % (time.time() - t0), flush=True)
    b = shapely.point_on_surface(F)
    tr = STRtree(P)
    i, j = tr.query(b, predicate="within")
    A = shapely.area(P)
    kod = np.zeros(len(F), int)
    rodic = np.full(len(F), -1)
    best = np.full(len(F), np.inf)
    for a, c in zip(i, j):                      # při překryvu vyhrává menší plocha
        if A[c] < best[a]:
            best[a], kod[a], rodic[a] = A[c], K[c], c
    uvnitr = shapely.within(b, RAM)
    F, kod, rodic = F[uvnitr], kod[uvnitr], rodic[uvnitr]
    delena = np.bincount(rodic[rodic >= 0], minlength=len(P)) > 1
    print("bez třídy", int((kod == 0).sum()), "%.0f m2" % shapely.area(F[kod == 0]).sum())
    # třísky a díry bez třídy přidej sousedovi s nejdelší společnou hranicí
    for kolo in range(4):
        a = shapely.area(F)
        o = shapely.length(shapely.boundary(F))
        tenka = 2 * a / np.maximum(o, 1e-6)
        zle = (a < 0.35) | (tenka < 0.07) | (kod == 0) & (a < 400) | (rodic >= 0) & delena[rodic] & ((tenka < .24) | (a < .8))
        if not zle.any():
            break
        tr = STRtree(F)
        I = np.nonzero(zle)[0]
        qi, qj = tr.query(F[I], predicate="intersects")
        m = I[qi] != qj
        qi, qj = I[qi[m]], qj[m]
        l = shapely.length(shapely.intersection(shapely.boundary(F[qi]), shapely.boundary(F[qj])))
        dobry = l > 0.02
        cil = {}
        for x, y, w in zip(qi[dobry], qj[dobry], l[dobry]):
            w = w * (0.2 if zle[y] else 1)
            if w > cil.get(x, (0, 0))[0]:
                cil[x] = (w, y)
        sk = {}
        hotovo = set()
        for x, (w, y) in cil.items():
            if y in cil and cil[y][1] == x and y > x:
                continue
            if zle[y] and y in cil:
                continue
            sk.setdefault(y, []).append(x)
            hotovo.add(x)
        for y, xs in sk.items():
            g = shapely.union_all(np.array([F[y]] + [F[x] for x in xs], object), grid_size=0.005)
            F[y] = max(shapely.get_parts(g), key=lambda q: q.area) if g.geom_type != "Polygon" else g
        zb = np.ones(len(F), bool)
        zb[list(hotovo)] = False
        F, kod, rodic = F[zb], kod[zb], rodic[zb]
        print("kolo", kolo, "třísek", int(zle.sum()), "sloučeno", len(hotovo), "%.0f s" % (time.time() - t0), flush=True)
        if not hotovo:
            break
    kod[kod == 0] = 402
    S = [(KOD.get(int(k), "trava"), int(k), f, int(r)) for k, f, r in zip(kod, F, rodic)]
    uloz("plochy_tm.pkl", S)                            # druhy.py → plochy0.pkl (pohled shora); plochy.pkl (povrch na zemi) skládá tools/uzly/resic.py
    c = {}
    for t, k, f, _ in S:
        c[t] = c.get(t, 0) + 1
    print(len(S), c, "%.0f s" % (time.time() - t0))


if __name__ == "__main__":
    sys.exit(main())
