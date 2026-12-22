"""Co je na každé ploše technické mapy opravdu vidět: zeleň (NDVI z infračerveného snímku), jarní zeleň bez listí, jas, barva a zrnitost.

python3 snimek_ploch.py → v2/snimek_ploch.pkl: pole po plochách plochy_tm.pkl (stejné pořadí). Okraje 0,4 m se nepočítají.
"""
import os
import time

import cv2
import numpy as np
import shapely

from spolecne import DATA, uloz, vystup

S, X0, Z0, NX, NZ = 409.6, -2048., -1433.6, 9, 7
PX = 5                                                   # bodů na metr
JM = ["n", "ndvi", "zelen", "jaro", "jas", "b", "a", "stin", "zrno"]


def cti(f, n):
    im = cv2.imread(f) if os.path.exists(f) else None
    return np.zeros((n, n, 3), np.uint8) if im is None else im


def orto5(i, j):
    """Dlaždice 409,6 m ze čtyř dlaždic po 5 cm: barva po 20 cm a zrnitost povrchu."""
    o, z = np.zeros((2048, 2048, 3), np.uint8), np.zeros((2048, 2048), np.float32)
    for u in (0, 1):
        for v in (0, 1):
            im = cti(DATA + "orto5/d_%d_%d.jpg" % (2 * i + u, 2 * j + v), 4096)
            o[v * 1024:v * 1024 + 1024, u * 1024:u * 1024 + 1024] = cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA)
            g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
            h = np.abs(cv2.GaussianBlur(g, (0, 0), .8) - cv2.GaussianBlur(g, (0, 0), 2.6)) / np.maximum(cv2.blur(g, (41, 41)), 12)
            z[v * 1024:v * 1024 + 1024, u * 1024:u * 1024 + 1024] = cv2.resize(np.minimum(h, .15), (1024, 1024), interpolation=cv2.INTER_AREA)
    return o, z


def main():
    P = vystup("plochy_tm.pkl")
    A = np.zeros((len(P), len(JM)))
    B = np.array([p[2].bounds for p in P])
    G = np.array([p[2] for p in P], object)
    tenke = 4 * shapely.area(G) / np.maximum(shapely.length(shapely.boundary(G)), 1e-6) / 2 < 2.2
    t = time.time()
    for i in range(NX):
        for j in range(NZ):
            x0, z0 = X0 + i * S, Z0 + j * S
            k = np.flatnonzero((B[:, 0] < x0 + S) & (B[:, 2] > x0) & (B[:, 1] < z0 + S) & (B[:, 3] > z0))
            if not len(k):
                continue
            L = np.zeros((2048, 2048), np.int32)
            for q in k:
                p = P[q][2]
                r = [np.round(((np.asarray(c.coords) - (x0, z0)) * PX - .5) * 16).astype(np.int32) for c in [p.exterior, *p.interiors]]
                cv2.fillPoly(L, r, int(q) + 1, cv2.LINE_8, 4)
            for q in k:
                p = P[q][2]
                r = [np.round(((np.asarray(c.coords) - (x0, z0)) * PX - .5) * 16).astype(np.int32) for c in [p.exterior, *p.interiors]]
                cv2.polylines(L, r, True, 0, 3, cv2.LINE_8, 4)
            for q in k[tenke[k]]:                        # úzké proužky (zeleň mezi chodníkem a parkovištěm): celé až k hraně
                for p in shapely.get_parts(shapely.buffer(P[q][2], -.13)):
                    if p.geom_type == "Polygon" and not p.is_empty:
                        cv2.fillPoly(L, [np.round(((np.asarray(c.coords) - (x0, z0)) * PX - .5) * 16).astype(np.int32) for c in [p.exterior, *p.interiors]], int(q) + 1, cv2.LINE_8, 4)
            o, zr = orto5(i, j)
            ir = cti(DATA + "infra/i_%d_%d.jpg" % (i, j), 2048).astype(np.float32)
            ndvi = (ir[..., 2] - ir[..., 1]) / np.maximum(ir[..., 2] + ir[..., 1], 20)
            f = o.astype(np.float32)
            s = np.maximum(f.sum(2), 30)
            exg = (2 * f[..., 1] - f[..., 2] - f[..., 0]) / s
            lab = cv2.cvtColor(o, cv2.COLOR_BGR2LAB).astype(np.float32)
            ok = o.any(2) & ir.any(2)
            m = (L > 0) & ok
            svet = m & (lab[..., 0] > 70)                # barvu a jas měřit jen mimo stíny
            l_ = L[m] - 1
            n = len(P)
            A[:, 0] += np.bincount(l_, minlength=n)
            for q, v in ((1, ndvi), (2, (ndvi > .13).astype(np.float32)), (7, (lab[..., 0] <= 70).astype(np.float32)), (8, zr)):
                A[:, q] += np.bincount(l_, v[m], minlength=n)
            ls = L[svet] - 1
            for q, v in ((3, (exg > .045).astype(np.float32)), (4, lab[..., 0]), (5, lab[..., 2] - 128), (6, lab[..., 1] - 128)):
                A[:, q] += np.bincount(ls, v[svet], minlength=n)
        print(i, "%.0f s" % (time.time() - t), flush=True)
    n = np.maximum(A[:, 0], 1)
    sv = np.maximum(A[:, 0] - A[:, 7], 1)
    R = {JM[0]: A[:, 0] / PX ** 2}
    for q in (1, 2, 7, 8):
        R[JM[q]] = A[:, q] / n
    for q in (3, 4, 5, 6):
        R[JM[q]] = A[:, q] / sv
    uloz("snimek_ploch.pkl", R)
    K = np.array([p[0] for p in P])
    for d in sorted(set(K)):
        m = (K == d) & (R["n"] > 15)
        print("%-10s %4d ndvi %s zeleň %s jaro %s jas %s b %s" % (d, m.sum(), *[np.round(np.percentile(R[q][m], [10, 50, 90]), 2) if m.any() else "" for q in ("ndvi", "zelen", "jaro", "jas", "b")]))


if __name__ == "__main__":
    main()
