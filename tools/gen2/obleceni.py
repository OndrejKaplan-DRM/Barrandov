"""Oblečení postav: každému kusu sítě přiřadí, co to je (vršek, kalhoty nebo sukně, boty, ruce), a průměrný jas látky; zapíše do čtvrté složky polohy vrcholů v lide.bin.

Shader pak přebarvuje celý kus najednou. Dřív rozhodoval podle místa v textuře a tmavosti bodu: rukávy a boky kalhot zůstávaly černé a zbytek dostal barvu.
Kus = ostrov v rozložené textuře (trojúhelníky spojené společnými vrcholy v UV); druh podle kostí, které jeho vrcholy nesou."""
import json

import cv2
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

W = "/home/claude/barrandov/web/data/"
VRSEK, HLAVA, SPODEK, BOTY, KUZE = 0, 1, 2, 3, 4
KOST = np.array([VRSEK, SPODEK, VRSEK, VRSEK, VRSEK, VRSEK, HLAVA, *[VRSEK, VRSEK, VRSEK, KUZE] * 2, *[SPODEK, SPODEK, BOTY, BOTY] * 2])


def je_kuze(a):
    r, g, b = a[..., 2] / 255., a[..., 1] / 255., a[..., 0] / 255.
    rg, gb = r / np.maximum(g, .01), g / np.maximum(b, .01)
    return (r > .3) & (rg > 1.13) & (rg < 3.6) & (gb > 1.03)


def main():
    M = json.load(open(W + "lide.json"))
    b = bytearray(open(W + "lide.bin", "rb").read())
    S = [cv2.imread(W + "lide_%d.webp" % i) for i in range(3)]
    vypis = []
    for k, p in enumerate(M["lide"]):
        pg, t = divmod(k * 2, 16)
        y, x = divmod(t, 4)
        T = S[pg][y * 512:(y + 1) * 512, x * 512:(x + 1) * 512]
        K = je_kuze(T)
        L = T[..., 2] * .3 + T[..., 1] * .6 + T[..., 0] * .1
        kresba = None
        for lod, (o, nv, ni) in enumerate(p["lod"]):
            v = np.frombuffer(b, np.uint8, nv * 24, o).reshape(nv, 24)
            w4 = np.frombuffer(b, np.int16, nv * 12, o).reshape(nv, 12)[:, 3].copy()
            hl = (w4 % 8) == HLAVA if (w4 > 1).any() else w4 > 0
            uv = np.frombuffer(b, np.uint16, nv * 12, o).reshape(nv, 12)[:, 6:8] / 65535.
            jo, we = v[:, 16:20].astype(int), v[:, 20:24] / 255.
            I = np.frombuffer(b, np.uint16, ni, o + nv * 24).reshape(-1, 3).astype(int)
            _, u = np.unique(np.round(uv * 4096).astype(int) @ [1, 8192] + hl * 10 ** 8, return_inverse=True)
            E = np.concatenate([u[I[:, [0, 1]]], u[I[:, [1, 2]]]])
            n, c = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(u.max() + 1,) * 2), directed=False)
            c = c[u]
            vaha = np.zeros((n, 5))
            for q in range(4):
                np.add.at(vaha, (c, KOST[np.minimum(jo[:, q], 22)]), we[:, q])
            druh = vaha.argmax(1)
            jas = np.zeros(n)
            for i in range(n):
                m = np.zeros((512, 512), np.uint8)
                tr = I[c[I[:, 0]] == i]
                cv2.fillPoly(m, [np.round(uv[q] * 511).astype(np.int32) for q in tr], 1)
                m = (m > 0) & ~K
                jas[i] = np.median(L[m]) / 255. if m.sum() > 20 else .4
            novy = np.where(hl, HLAVA, druh[c]) + 8 * np.clip(np.round(jas[c] * 31), 0, 31).astype(int)
            A = np.frombuffer(b, np.int16, nv * 12, o).reshape(nv, 12).copy()
            A[:, 3] = novy
            b[o:o + nv * 24] = A.tobytes()
            if lod == 0:
                vypis.append((k, p["n"], n, {int(d): round(float(np.average(jas[druh == d], weights=np.bincount(c, minlength=n)[druh == d] + 1e-3)), 2) for d in np.unique(druh)}))
    open(W + "lide.bin", "wb").write(b)
    for v in vypis:
        print(*v)
    H = [np.median(S[(k * 2 + 1) // 16][((k * 2 + 1) % 16 // 4) * 512 + 150:((k * 2 + 1) % 16 // 4) * 512 + 330, ((k * 2 + 1) % 4) * 512 + 90:((k * 2 + 1) % 4) * 512 + 170].reshape(-1, 3), 0)[::-1].astype(int).tolist() for k in range(len(M["lide"]))]
    print("barva tváří", H)


if __name__ == "__main__":
    main()
