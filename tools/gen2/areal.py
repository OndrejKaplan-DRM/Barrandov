"""Povrchy v areálu filmových ateliérů: technická mapa má 14 hektarů jako jednu zpevněnou plochu, ve skutečnosti jsou to cesty, štěrk, stavební pláně a louky.

Druh se čte z barvy snímku 5 cm: světle okrový povrch je udusaná cesta (mlat), šedý štěrk, zbytek tráva. Výsledek se ukládá do areal.pkl, snímek se nemění.
"""
import os
import sys

import cv2
import numpy as np
import shapely
from shapely.geometry import Point, Polygon

import znaceni5 as Z5
from rucne_plochy import poloz
from spolecne import OUT, uloz, vystup

K = .4                                                       # m na bod
BOD = (440, 600)                                             # leží uvnitř té velké plochy
NEJMENSI = 26.                                               # m2


def snimek(x0, z0, w, h):
    o = np.zeros((int(h / K), int(w / K), 3), np.uint8)
    for i in range(0, w, 80):
        for j in range(0, h, 80):
            q = cv2.resize(Z5.orto5(x0 + i, z0 + j, 1600), (200, 200), interpolation=cv2.INTER_AREA)
            e = o[int(j / K):int(j / K) + 200, int(i / K):int(i / K) + 200]
            e[:] = q[:e.shape[0], :e.shape[1]]
    return o


def precti(P):
    """[(druh, kód, Polygon)] uvnitř plochy P: nejdřív celá tráva, na ní cesty a štěrk."""
    x0, z0, x1, z1 = P.bounds
    x0, z0 = int(x0) - 2, int(z0) - 2
    L = cv2.cvtColor(cv2.medianBlur(snimek(x0, z0, int(x1 - x0) // 80 * 80 + 80, int(z1 - z0) // 80 * 80 + 80), 5), cv2.COLOR_BGR2LAB).astype(np.float32)
    l, u, v = L[..., 0] / 2.55, L[..., 1] - 128, L[..., 2] - 128
    g = lambda m, s: cv2.GaussianBlur(m.astype(np.float32), (0, 0), s / K)
    W = np.stack([g((l <= 60) & (l > 22) & (v >= 6) | (u < -2) & (l < 60) & (l > 22), 1.2), g((l > 60) & (v >= 6), 1.2), g((l > 46) & (v < 6) & (np.abs(u) < 4), 1.2)], -1)
    k = W.argmax(-1)
    o = [("trava", 401, P)]
    for c, druh, kod in ((1, "chodnik", 798), (2, "zpevnena", 794)):
        m = (k == c).astype(np.uint8)
        e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, e), cv2.MORPH_OPEN, e)
        H, st = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        q = lambda h: h[:, 0] * K + K / 2 + (x0, z0)
        T = []
        for i, h in enumerate(H):
            if st[0][i][3] < 0 and cv2.contourArea(h) * K * K > NEJMENSI:
                T.append(Polygon(q(h), [q(H[j]) for j in range(len(H)) if st[0][j][3] == i and cv2.contourArea(H[j]) * K * K > 10]).buffer(0))
        T = shapely.union_all(T).buffer(.7).buffer(-1.3).buffer(.6).simplify(.22)
        o += [(druh, kod, x) for x in shapely.get_parts(shapely.intersection(T, P)) if x.geom_type == "Polygon" and x.area > NEJMENSI]
    return o


def pridej(S):
    if not os.path.exists(OUT + "areal.pkl"):
        uloz("areal.pkl", precti(next(p for _, k, p in S if k == 1001 and p.contains(Point(BOD)))))
    A = vystup("areal.pkl")
    S = poloz(S, *A[0])
    for druh, kod in {(d, k) for d, k, _ in A[1:]}:
        S = poloz(S, druh, kod, shapely.union_all([p for d, k, p in A[1:] if k == kod]))
    return S


if __name__ == "__main__":
    A = precti(next(p for _, k, p in vystup("plochy0.pkl") if k == 1001 and p.contains(Point(BOD))))
    uloz("areal.pkl", A)
    print("areál ateliérů:", {k: (sum(1 for a in A if a[1] == k), round(sum(a[2].area for a in A if a[1] == k))) for k in {a[1] for a in A}})
    sys.exit()
