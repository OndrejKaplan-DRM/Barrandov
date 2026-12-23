"""Stěna rozdělená úhlopříčkou na dva klíny: zkroucený čtyřúhelník 3D modelu má dva trojúhelníky v mírně jiných rovinách, každý dostal vlastní
okna a na úhlopříčce okna končila šikmým řezem. Klíny, které se stýkají šikmou hranou a míří skoro stejně, jsou jedna stěna."""
from collections import defaultdict

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

SKORO = .9945                                            # kosinus 6°: zakřivené průčelí se stýká svislými hranami, toho se sloučení netýká


def _hrany(zd):
    """Šikmé hrany stěn (ani svislé, ani vodorovné): {(vrchol, vrchol): [pořadí stěn]}; vrcholy do 3 cm od sebe jsou týž bod."""
    P = np.concatenate([w["tri"].reshape(-1, 3) for w in zd])
    E = cKDTree(P).query_pairs(.03, output_type="ndarray")
    v = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (len(P), len(P))), False)[1].reshape(-1, 3)
    cis, H = np.repeat(np.arange(len(zd)), [len(w["tri"]) for w in zd]), defaultdict(list)
    T = P.reshape(-1, 3, 3)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        d = np.abs(T[:, a] - T[:, b])
        for i in np.flatnonzero((d[:, 2] > .8) & (np.hypot(d[:, 0], d[:, 1]) > .8)):
            H[min(v[i, a], v[i, b]), max(v[i, a], v[i, b])].append(int(cis[i]))
    return H


def slouc(zd, cteni=None):
    """Sloučí klíny na místě: největší díl převezme trojúhelníky, ostatní dostanou značku `slita`. `cteni` = {pořadí stěny: odečet průčelí}."""
    cteni = {} if cteni is None else cteni
    if not zd:
        return 0
    H, r = _hrany(zd), list(range(len(zd)))

    def koren(i):
        while r[i] != i:
            i = r[i]
        return i
    for L in H.values():
        for a, b in zip(L[:-1], L[1:]):
            if a != b and zd[a]["n"] @ zd[b]["n"] > SKORO:
                r[koren(a)] = koren(b)
    G = defaultdict(list)
    for i in range(len(zd)):
        G[koren(i)].append(i)
    n = 0
    for L in G.values():
        if len(L) < 2:
            continue
        okna = lambda i: len(cteni[i]["okna"]) + 2 * len(cteni[i]["lod"]) if i in cteni else -1
        i = max(L, key=lambda j: (okna(j), zd[j]["area"]))
        w = zd[i]
        ex = np.asarray(w["ex"], float)
        kraj = lambda t: (float((t @ ex).min()), float(t[..., 2].max()))
        stary, tri = kraj(w["tri"]), np.concatenate([zd[j]["tri"] for j in L])
        novy = kraj(tri)
        if i in cteni and (abs(stary[0] - novy[0]) > .02 or abs(stary[1] - novy[1]) > .02):      # odečet měří od levého horního rohu své části
            du, dy = stary[0] - novy[0], novy[1] - stary[1]
            f = dict(cteni[i])
            f["yp"] = f["yp"] + dy
            f["okna"] = [dict(o, x0=o["x0"] + du, x1=o["x1"] + du) for o in f["okna"]]
            f["lod"] = [dict(o, x0=o["x0"] + du, x1=o["x1"] + du) for o in f["lod"]]
            cteni[i] = f
        w.update(tri=tri, area=float(sum(zd[j]["area"] for j in L)))
        for j in L:
            if j != i:
                zd[j]["slita"] = True
                n += 1
    return n
