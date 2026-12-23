"""Komíny na šikmých střechách: malé hrboly fotogrammetrického povrchu nad rovinami střechy (dům s vyřazenou střechou má komíny z modelu města jen výjimečně).

Na půlmetrové mřížce se odečte výška střechy v modelu; osamělý hrbol nad 0,3 m a do 2 m² je komín, větší je vikýř nebo koruna stromu.
Výstup kominy.pkl: [(x, z, výška paty, výška hlavy, delší strana, natočení)]. Pustit po budovy.py, kreslí stavby.py.
"""
import sys

import cv2
import numpy as np
import shapely

from spolecne import DATA, O, X0, X1, Z0, Z1, uloz, vystup

M0, N0 = -2160., -1440.                                  # počátek povrchu z fotogrammetrie, půl metru na bod


def rastr(T, x0, z0, w, h):
    """Výška střechy z trojúhelníků na mřížce po půl metru (nejvyšší plocha)."""
    x, z = np.meshgrid(x0 + (np.arange(w) + .5) * .5, z0 + (np.arange(h) + .5) * .5)
    R = np.full((h, w), -999.)
    for a, b, c in T:
        d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
        if abs(d) < 1e-6:
            continue
        u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d
        v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
        m = (u > -1e-3) & (v > -1e-3) & (u + v < 1.001)
        R[m] = np.maximum(R[m], (u * a[1] + v * b[1] + (1 - u - v) * c[1])[m])
    return R


def main():
    from budovy0 import nacti_vse
    from strechy_barvy import strme
    S = np.load(DATA + "mesh_dsm_05.npy", mmap_mode="r")
    jsou = {w["b"] for w in vystup("budovy.pkl")["info"]}
    B, _ = nacti_vse()
    out, domu, odhad, r_ = [], 0, 0, np.random.RandomState(7)
    for k, q in B.items():
        if k not in jsou:
            continue
        t = np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1)
        c = t.reshape(-1, 3)
        if c[:, 0].min() < max(X0, M0) + 3 or c[:, 0].max() > min(X1, M0 + 4608) - 3 or c[:, 2].min() < max(Z0, N0) + 3 or c[:, 2].max() > min(Z1, N0 + 2880) - 3:
            continue
        for U, s in strme(t):
            if not 25 < U.area < 700:
                continue
            i0, j0 = int((U.bounds[0] - M0) * 2) - 1, int((U.bounds[1] - N0) * 2) - 1
            w, h = int((U.bounds[2] - U.bounds[0]) * 2) + 4, int((U.bounds[3] - U.bounds[1]) * 2) + 4
            x0, z0 = M0 + i0 / 2, N0 + j0 / 2
            R = rastr(s, x0, z0, w, h)
            D = np.asarray(S[j0:j0 + h, i0:i0 + w], float) - 300 - R
            x, z = np.meshgrid(x0 + (np.arange(w) + .5) * .5, z0 + (np.arange(h) + .5) * .5)
            m = (R > -900) & shapely.contains_xy(U.buffer(-.55), x, z)
            if m.sum() < 30 or abs(np.median(D[m])) > .5:
                continue                                 # fotogrammetrie tu má jiný dům nebo strom přes střechu
            D -= np.median(D[m])
            n, L, st, _ = cv2.connectedComponentsWithStats(((D > .3) & m).astype(np.uint8), connectivity=8)
            H = []
            for i in range(1, n):
                g = L == i
                if st[i, 4] > 8 or max(st[i, 2], st[i, 3]) > 5 or D[g].max() > 3.5:
                    continue
                kr = cv2.dilate(g.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~g & (R > -900)
                if D[g].max() - np.median(D[kr]) < .28:
                    continue
                H.append((float(D[g].max()), float((x[g] * D[g]).sum() / D[g].sum()), float((z[g] * D[g]).sum() / D[g].sum()), int(st[i, 4]), float(R[g].min())))
            H.sort(reverse=True)
            r = np.asarray(U.minimum_rotated_rectangle.exterior.coords)[:3]
            e = max(r[1] - r[0], r[2] - r[1], key=lambda v: np.hypot(*v))
            if not H and U.area > 60 and U.area < 260 and r_.rand() < .7:
                o = R * m                                # dům bez zřetelného hrbolu: komín u hřebene ve třetině délky (odhad)
                f = (x - U.centroid.x) * e[0] + (z - U.centroid.y) * e[1]
                g = m & (np.abs(f / np.hypot(*e) ** 2 - r_.choice([-.2, .2])) < .06)
                if g.any():
                    i = np.unravel_index(np.where(g, o, -999.).argmax(), o.shape)
                    H, odhad = [(.4, float(x[i]), float(z[i]), 3, float(R[i]))], odhad + 1
            for v, a, b, p, y in H[:3]:
                y_ = float(R[min(h - 1, int((b - z0) * 2)), min(w - 1, int((a - x0) * 2))])
                out.append((round(a, 2), round(b, 2), round(y - .3, 2), round(y_ + min(max(v * 1.5 + .35, .9), 2.1), 2), .5 if p < 3 else .85, round(float(np.arctan2(e[1], e[0])), 3)))
            domu += bool(H)
    uloz("kominy.pkl", out)
    print("komínů", len(out), "na", domu, "střechách, z toho odhadem", odhad)


class Kominy:
    """Zděná hlava, betonová krycí deska a průduchy; kreslí se jen zblízka."""

    def __init__(self, S):
        self.S = S

    def vse(self):
        G, K = self.S.G, vystup("kominy.pkl")
        r = np.random.RandomState(11)
        with self.S.zblizka():
            for x, z, y0, y1, d, a in K:
                e = np.array([np.cos(a), np.sin(a)])
                barva, druh = [((150, 84, 62), "cihla"), ((176, 166, 150), "omitka"), ((128, 74, 56), "cihla"), ((112, 112, 110), "beton")][r.choice(4, p=(.4, .3, .2, .1))]
                G.b(barva, druh).kvadr((x, y0, z), e, d, y1 - y0, .46)
                G.b((134, 132, 126), "beton").kvadr((x, y1, z), e, d + .14, .07, .6, True)
                for u in ((0.,) if d < .7 else (-.2, .2)):
                    G.b((88, 86, 82), "kov").trubka([[x + e[0] * u, y1 + .05, z + e[1] * u], [x + e[0] * u, y1 + .32, z + e[1] * u]], .085, 7)
        return len(K)


if __name__ == "__main__":
    sys.exit(main())
