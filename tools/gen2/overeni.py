"""Ověření přerušovaných čar proti snímku 5 cm: jas podél čáry se porovná s ideálním střídáním čárka × mezera.

Řetězení kousků (retezy.py) umí z pěti náhodných úlomků složit pravidelnou řadu půlmetrových čárek. Skutečná řada má s jasem na snímku shodu
(korelaci) 0,5–0,98, vymyšlená kolem nuly. Když jiný vzor sedí výrazně lépe, čáru přepíše; když nesedí žádný, vynechá ji.
"""
import cv2
import numpy as np
import shapely

import retezy as RZ
import znaceni5 as Z5
from spolecne import OUT

DOSAH = 1238.                                                # východněji snímek 5 cm není
DROBNE = ((.5, .5), (1., 1.), (3., 3.))                      # vzory, které se dají složit z náhodných úlomků


def profil(K, s, a, b, krok=.05):
    """Jas podél čáry proti jejímu okolí: (délky, kontrast) nebo None."""
    t = np.arange(a, b, krok)
    if len(t) < 20:
        return None
    P = np.stack([np.interp(t, s, K[:, 0]), np.interp(t, s, K[:, 1])], -1)
    D = np.gradient(P, axis=0)
    D /= np.hypot(*D.T)[:, None] + 1e-9
    x0, z0 = P.min(0) - 1.5
    n = int(max(P[:, 0].max() + 1.5 - x0, P[:, 1].max() + 1.5 - z0) * 20) + 2
    if n > 6000:
        return None
    g = cv2.cvtColor(Z5.orto5(x0, z0, n), cv2.COLOR_BGR2GRAY).astype(np.float32)

    def f(o):
        return cv2.remap(g, ((P[:, 0] - D[:, 1] * o - x0) * 20 - .5).astype(np.float32), ((P[:, 1] + D[:, 0] * o - z0) * 20 - .5).astype(np.float32), cv2.INTER_LINEAR).ravel()
    st, ok = np.mean([f(o) for o in (-.08, 0, .08)], 0), np.mean([f(o) for o in (-.45, -.38, .38, .45)], 0)
    return t, (st - ok) / (ok + 20)


def shoda(t, p, V):
    """Korelace jasu s řadou čárek V a rozdíl jasu čárky a mezery; pásmo 7 cm u konců čárek se nepočítá."""
    m, g = np.zeros(len(t)), np.ones(len(t), bool)
    for v in V:
        m[(t >= v[0]) & (t <= v[1])] = 1
        g &= np.minimum(np.abs(t - v[0]), np.abs(t - v[1])) > .07
    if g.sum() < 10 or m[g].std() < .1 or p[g].std() < 1e-4:
        return 0., 0.
    return float(np.corrcoef(m[g], p[g])[0, 1]), float(p[g & (m > 0)].mean() - p[g & (m == 0)].mean())


def nejlepsi(t, p):
    """Vzor a posun, které jasu odpovídají nejlépe: (shoda, rozdíl, vzor, čárky)."""
    o = (0., 0., None, [])
    for L, G, _ in RZ.VZORY:
        for f in np.arange(0, L + G, .1):
            W = [(q, q + L, (L, G)) for q in np.arange(t[0] + f - L - G, t[-1], L + G)]
            cele = [w for w in W if w[0] > t[0] - .3 and w[1] < t[-1] + .3]
            if len(cele) < 2:
                continue
            c, d = shoda(t, p, W)
            if c > o[0]:
                o = (c, d, (L, G), cele)
    return o


def behy(V):
    """Souvislé řady čárek stejného vzoru."""
    R = []
    for v in sorted((v for v in V if not isinstance(v[2], str)), key=lambda v: v[0]):
        if R and v[2] == R[-1][-1][2] and v[0] - R[-1][-1][1] < v[2][1] * 1.6 + .4:
            R[-1].append(v)
        else:
            R.append([v])
    return R


def oprav(K, s, V, pocty):
    """Čáry V podél křivky K s ověřenými vzory; pocty = počitadlo výsledků."""
    K = np.asarray(K)
    ven = [v for v in V if isinstance(v[2], str)]
    for r in behy(V):
        a, b, vz = r[0][0], r[-1][1], r[0][2]
        x = np.interp((a + b) / 2, s, K[:, 0])
        k = min(1., vz[1] / 2)
        pr = profil(K, s, max(0., a - k), min(s[-1], b + k)) if len(r) > 1 and x < DOSAH else None
        if pr is None:
            if x < DOSAH and vz in DROBNE:
                pocty["bez dokladu"] += 1
            else:
                ven += r
            continue
        c = shoda(*pr, r)[0]
        if c >= ((.45 if len(r) > 9 else .62) if vz in DROBNE else .2):
            ven += r
            pocty["potvrzeno"] += 1
            continue
        n = nejlepsi(*pr)
        if n[0] > .75 and n[1] > .04 and n[2] not in DROBNE:
            ven += [[q0, q1, vz_] for q0, q1, vz_ in n[3]]
            pocty["jiný vzor"] += 1
        else:
            pocty["vyřazeno"] += 1
    ven.sort(key=lambda q: q[0])
    return ven


def bez_aut(out, prechody):
    """Vyřadí značky, které leží na rozpoznaném vozidle a mimo něj nepokračují: lesk karoserie a bílé střechy dodávek nejsou nátěr."""
    A = np.load(OUT + "auta5.npy")
    c, s = np.cos(A[:, 2]), np.sin(A[:, 2])
    u, v = np.c_[c, s] * A[:, 3:4] / 2, np.c_[-s, c] * A[:, 4:5] / 2
    B = shapely.polygons(np.stack([A[:, :2] + u + v, A[:, :2] + u - v, A[:, :2] - u - v, A[:, :2] - u + v], 1))
    G = np.array([o[1] for o in out], object)
    i, j = shapely.STRtree(B).query(G, predicate="intersects")
    kryto = np.zeros(len(G))
    np.maximum.at(kryto, i, shapely.area(shapely.intersection(G[i], B[j])) / np.maximum(shapely.area(G[i]), 1e-6))
    t = shapely.STRtree(G)
    pryc = set()
    for k in np.flatnonzero(kryto > .7):
        if not prechody.is_empty and prechody.distance(G[k]) < .6:
            continue                                     # pruh přechodu pod stojícím autem
        q = shapely.get_coordinates(G[k].minimum_rotated_rectangle)[:3]
        a, b = q[1] - q[0], q[2] - q[1]
        e = a if np.hypot(*a) > np.hypot(*b) else b
        d = np.hypot(*e)
        m = shapely.get_coordinates(G[k].centroid)[0]
        l = shapely.LineString([m - e / d * (d / 2 + 5), m + e / d * (d / 2 + 5)]).buffer(.14)
        if not any(kryto[h] < .7 and shapely.intersection(G[h], l).area > .5 * min(G[h].area, .4) for h in t.query(l, predicate="intersects") if h != k):
            pryc.add(k)
    return [o for k, o in enumerate(out) if k not in pryc], len(pryc)


def modre(Z, vozovka):
    """Modrá čára bývá zídka, hrana střechy nebo bílý nátěr ve stínu (ze 24 prohlédnutých nebyla modrá ani jedna).
    Zůstanou jen celé řady stání; čárka v ose jiných bílých čárek je bílá."""
    M = [i for i, q in enumerate(Z) if q[0] == "modra"]
    if not M:
        return Z
    P = np.array([Z[i][1] for i in M], object)
    B = np.array([q[1] for q in Z if q[0] == "bila"], object)
    tm, tb = shapely.STRtree(P), shapely.STRtree(B)
    shapely.prepare(vozovka)

    def osa(p):
        b = np.asarray(p.minimum_rotated_rectangle.exterior.coords)[:3]
        e = max(b[1] - b[0], b[2] - b[1], key=lambda v: np.hypot(*v))
        d = np.hypot(*e)
        return np.asarray(p.centroid.coords[0]), e / max(d, 1e-6), d
    pryc, bila = set(), set()
    for i, p in zip(M, P):
        c, e, d = osa(p)
        rada = sum(abs(e @ osa(P[j])[1]) > .98 for j in tm.query(p, predicate="dwithin", distance=8.)) - 1
        if rada >= 3:
            continue
        v = 0
        if 1.2 < d < 6.5 and vozovka.contains(shapely.Point(c)):
            for j in tb.query(p, predicate="dwithin", distance=14.):
                c2, e2, d2 = osa(B[j])
                v += abs(e @ e2) > .99 and abs((c2 - c) @ [-e[1], e[0]]) < .35 and .5 < d2 / d < 2.
        (bila if v else pryc).add(i)
    print("modré čáry", len(M), "z toho bílých ve stínu", len(bila), "zahozeno", len(pryc))
    return [("bila", *q[1:]) if i in bila else q for i, q in enumerate(Z) if i not in pryc]
