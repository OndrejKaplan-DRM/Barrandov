"""Zaparkovaná auta ze snímku 5 cm: rozpoznání natočených vozidel hotovou sítí YOLO11-OBB (DOTA), barva ze střechy vozu.

Spouští se v odděleném prostředí s knihovnou ultralytics (viz docs/PODKLADY.md), do aplikace se dostanou jen polohy, délky a barvy.
python auta5.py váhy.pt výstup.npy [x0 z0 x1 z1]. Výstup: pole [x, z, úhel, délka, šířka, jistota, druh, r, g, b]; úhel jako v auta.bin.
"""
import math
import os
import sys
import time

import cv2
import numpy as np

D = "/home/claude/barrandov/data/orto5/d_%d_%d.jpg"
X05, Z05 = -2048., -1433.6                               # levý horní roh dlaždice 0, 0 (4096 bodů po 5 cm)
T, KROK = 102.4, 80.                                     # výřez 1 024 bodů po 10 cm, posun s přesahem přes délku auta
_c = {}


def vyrez(x, z, m):
    """Výřez m × m metrů v plném rozlišení."""
    n = int(round(m * 20))
    a0, b0 = int(round((x - X05) * 20)), int(round((z - Z05) * 20))
    o = np.zeros((n, n, 3), np.uint8)
    for i in range(a0 // 4096, (a0 + n - 1) // 4096 + 1):
        for j in range(b0 // 4096, (b0 + n - 1) // 4096 + 1):
            f = D % (i, j)
            if f not in _c:
                if len(_c) > 5:
                    _c.pop(next(iter(_c)))
                _c[f] = cv2.imread(f) if os.path.exists(f) else None
            im = _c[f]
            if im is None:
                continue
            u0, u1, v0, v1 = max(a0, i * 4096), min(a0 + n, i * 4096 + 4096), max(b0, j * 4096), min(b0 + n, j * 4096 + 4096)
            o[v0 - b0:v1 - b0, u0 - a0:u1 - a0] = im[v0 - j * 4096:v1 - j * 4096, u0 - i * 4096:u1 - i * 4096]
    return o


def barva(im, cx, cy, a, l, w):
    """Barva laku: střední hodnota kapoty a střechy bez skel (tmavé pruhy) a odlesků."""
    M = cv2.getRotationMatrix2D((cx, cy), math.degrees(a), 1.)
    n, h = int(l * 20 * .86), int(w * 20 * .55)
    M[0, 2] += n / 2 - cx
    M[1, 2] += h / 2 - cy
    r = cv2.warpAffine(im, M, (max(n, 4), max(h, 4))).reshape(-1, 3).astype(np.float32)
    j = r.mean(1)
    lo, hi = np.percentile(j, [38, 88])
    q = r[(j >= lo) & (j <= hi)]
    return q.mean(0)[::-1] if len(q) else r.mean(0)[::-1]


def main():
    import torch
    from ultralytics import YOLO
    torch.set_num_threads(int(os.environ.get("VLAKEN", 2)))
    m = YOLO(sys.argv[1])
    jm = m.names
    auto = {k: (1 if "large" in v else 0) for k, v in jm.items() if "vehicle" in v}
    x0, z0, x1, z1 = map(float, sys.argv[3:7]) if len(sys.argv) > 6 else (-2048., -1433.6, 1434., 1280.)
    R, t, n = [], time.time(), 0
    for z in np.arange(z0, z1, KROK):
        for x in np.arange(x0, x1, KROK):
            im = vyrez(x, z, T)
            if (im.max(2) > 0).mean() < .3:
                continue
            q = m.predict(cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA), imgsz=1024, conf=.12, iou=.5, classes=list(auto), verbose=False, max_det=900)[0].obb
            n += 1
            for (u, v, w, h, a), c, k in zip(q.xywhr.tolist(), q.conf.tolist(), q.cls.tolist()):
                w, h, u, v = w / 10, h / 10, u / 10, v / 10
                if w < h:
                    w, h, a = h, w, a + math.pi / 2
                if not (2.9 < w < 19 and 1.1 < h < 4.2):
                    continue
                kraj = min(u, v, T - u, T - v)
                b = barva(im, u * 20, v * 20, a, w, h)
                R.append((x + u, z + v, (-a) % (2 * math.pi), w, h, c, auto[int(k)], *b, kraj))
        print("%.0f %d výřezů %d vozidel %.0f s" % (z, n, len(R), time.time() - t), flush=True)
    R = np.array(R)
    # totéž auto z překrytých výřezů: nechat to s vyšší jistotou, dál od kraje výřezu
    o = np.argsort(-(R[:, 5] + .3 * (R[:, 10] > 3)))
    R = R[o]
    ziv = np.ones(len(R), bool)
    G = {}
    for i, r in enumerate(R):
        k = (int(r[0] // 4), int(r[1] // 4))
        for a in range(-1, 2):
            for b in range(-1, 2):
                for j in G.get((k[0] + a, k[1] + b), ()):
                    d = np.hypot(R[j, 0] - r[0], R[j, 1] - r[1])
                    if d < max(1.15, .28 * min(R[j, 3], r[3])):
                        ziv[i] = False
        if ziv[i]:
            G.setdefault(k, []).append(i)
    R = R[ziv, :10]
    np.save(sys.argv[2], R)
    print("vozidel", len(R), "jistota", np.percentile(R[:, 5], [10, 50, 90]).round(2), "délka", np.percentile(R[:, 3], [10, 50, 90]).round(2))


if __name__ == "__main__":
    main()
