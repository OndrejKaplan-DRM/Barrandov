"""2. krok fasád: průměrný vzor každého typu sekce, z něj čistá okna a lodžie."""
import sys

import cv2
import numpy as np

import fasada as F
from fasada import RES
from spolecne import uloz, vystup


def prumer(L, t):
    """Zarovnaný průměr map všech stěn typu."""
    n, W = t["n"], t["W"]
    A = {k: 0 for k in ("f", "D", "M")}
    w = 0
    for i, z, k, c in t["cl"]:
        s = L[i]
        v = min(s["K"], 9) * s["vis"] * c * c
        zed = np.maximum(s["zed"].astype(np.float32), .02)
        R = np.clip(s["M"].astype(np.float32) / zed[None], 0, 4)
        for q, a in (("f", s["f"]), ("D", s["D"]), ("M", R)):
            a = cv2.resize(a.astype(np.float32), (W, n), interpolation=cv2.INTER_LINEAR)
            a = a[:, ::-1] if z else a
            A[q] = A[q] + np.roll(a, k, 0) * v
        w += v
    return {k: v / w for k, v in A.items()}


if __name__ == "__main__":
    L, T = vystup("fasady1.pkl")
    T.sort(key=lambda t: -sum(L[c[0]]["area"] for c in t["cl"]))
    R = []
    for t in T[int(sys.argv[2]):int(sys.argv[3])]:
        a = prumer(L, t)
        O, z = F.najdi(a["f"], a["D"], t["n"], t["W"])
        r = dict(n=t["n"], K=len(t["cl"]), M=np.clip(a["M"] * .35, 0, 1))
        R.append(F.ukaz("%d" % t["cl"][0][0], r, O, z, 3))
    H, x = [[]], 0
    for v in R:
        if x + v.shape[1] > 2000 and H[-1]:
            H.append([])
            x = 0
        H[-1].append(v)
        x += v.shape[1] + 8
    Z = []
    for q in H:
        m = max(v.shape[0] for v in q)
        z = np.hstack([np.pad(v, ((0, m - v.shape[0] + 6), (0, 8), (0, 0))) for v in q])
        Z.append(np.pad(z, ((0, 0), (0, max(0, 2000 - z.shape[1])), (0, 0)))[:, :2000])
    cv2.imwrite(sys.argv[1], np.vstack(Z), [1, 86])
    print(np.vstack(Z).shape)
