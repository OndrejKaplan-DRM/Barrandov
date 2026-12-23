"""Porovnání: snímek stěny × čisté rozvržení. python3 ukaz3.py výstup.jpg (dům/stěna … | nahodne semínko počet [min. pater])"""
import pickle
import random
import sys

import cv2
import numpy as np

sys.path.insert(0, "/home/claude/barrandov/gen")
import okna  # noqa: E402
from spolecne import DATA, vystup

R = vystup("fasady3.pkl")
C = vystup("barvy.pkl")


def kresli(r, k=12.5, bi=None):
    W, H = int(r["sir"] * k), int(r["vys"] * k)
    im = np.zeros((H, W, 3), np.float32)
    P, yp = r["P"], r["yp"]
    pole = r["pole"].copy()
    if bi and bi[0] in C and bi[1] in C[bi[0]][0]:
        J, pal = C[bi[0]]
        pole = pal[J[bi[1]]].astype(np.float32)
    m = np.isfinite(pole[..., 0])
    med = np.nanmedian(pole[m], 0) if m.any() else np.float32([.4, .4, .4])
    pole[~m] = med
    for q in range(pole.shape[0]):
        f = yp + (q >> 1) * P
        y0, y1 = (f - P, f - .9) if q % 2 == 0 else (f - .9, f)
        for x in range(pole.shape[1]):
            im[max(0, int(y0 * k)):max(0, int(y1 * k)), int(x * .3 * k):int((x + 1) * .3 * k)] = pole[q, x]
    im[int((yp + (pole.shape[0] // 2 - 1) * P) * k):] = med * .8
    v = okna.srgb(im)[:, :, ::-1].copy()
    for kk in range(r["nk"]):
        f = yp + kk * P
        for l in r["lod"]:
            if not l.get("patra", -1) >> kk & 1:
                continue
            a, b = int(l["x0"] * k), int(l["x1"] * k)
            cv2.rectangle(v, (a, int((f - 2.55) * k)), (b, int(f * k)), (45, 42, 40), -1)
            cv2.rectangle(v, (a, int((f - 1.05) * k)), (b, int(f * k)), (165, 160, 150), -1)
        for o in r["okna"]:
            s = f - r["par"] + o["r"]
            if o["m"][kk] < 0 or not o.get("patra", -1) >> kk & 1:
                continue
            c = (235, 235, 230) if o["m"][kk] > 1.6 or o["vid"][kk] < .5 else (80, 80, 255)
            a, b = (int(o["x0"] * k), int((s - o["h"]) * k)), (int(o["x1"] * k), int(s * k))
            cv2.rectangle(v, a, b, c, -1)
            cv2.rectangle(v, (a[0] + 1, a[1] + 1), (b[0] - 1, b[1] - 1), (70, 60, 50), -1)
    return v


def slozena(b, i, k):
    """Rozvržení stěny i s vodorovnými díly (fasady5.py)."""
    v, m = kresli(R[b, i], k, (b, i)), 1
    while (b, 10000 * m + i) in R:
        q = R[b, 10000 * m + i]
        y = int(q["od"] * k)
        v[y:] = kresli(q, k, (b, 10000 * m + i))[y:v.shape[0]]
        m += 1
    return v


def main():
    a = sys.argv[2:]
    if a[0] == "nahodne":
        K = [k for k, r in R.items() if r["nk"] >= (int(a[3]) if len(a) > 3 else 5) and r["sir"] > 8]
        random.Random(int(a[1])).shuffle(K)
        K = K[:int(a[2])]
    else:
        K = [k for k in (tuple(map(int, q.split("/"))) for q in a) if k in R]
    V = []
    for b, i in K:
        s = pickle.load(open(DATA + "fas/%d.pkl" % b, "rb"))["walls"][i]
        im, d = okna.load(s)
        al, ok, sh = okna.delight(im, d, s["n"])
        r = R[b, i]
        n = kresli(r, bi=(b, i))
        o = cv2.resize(okna.srgb(al)[:, :, ::-1], (n.shape[1], n.shape[0]))
        v = np.hstack([o, np.zeros((n.shape[0], 5, 3), np.uint8), n])
        cv2.putText(v, "%d/%d K%d s%d" % (b, i, r["nk"], r["sila"]), (4, 14), 0, .45, (255, 0, 255), 1, cv2.LINE_AA)
        V.append(v)
    H, x = [[]], 0
    for v in V:
        if x + v.shape[1] > 2300 and H[-1]:
            H.append([])
            x = 0
        H[-1].append(v)
        x += v.shape[1] + 12
    Z = []
    for q in H:
        m = max(v.shape[0] for v in q)
        z = np.hstack([np.pad(v, ((0, m - v.shape[0] + 8), (0, 12), (0, 0))) for v in q])
        Z.append(np.pad(z, ((0, 0), (0, max(0, 2300 - z.shape[1])), (0, 0)))[:, :2300])
    cv2.imwrite(sys.argv[1], np.vstack(Z), [1, 86])
    print(np.vstack(Z).shape)


if __name__ == "__main__":
    main()
