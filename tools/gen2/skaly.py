"""Skalní stěny: strmé přírodní svahy z výškopisu (1 m) → web/data/skaly.bin + skaly.json pro src/skaly.js.

Stěna = sklon nad 47° na trávě, v lese, na poli nebo ostatní ploše, aspoň 45 m² a dál než 1,5 m od zdí a domů. Dlaždice 64 × 64 m:
výšky po metru (Int16, cm nad nejnižším bodem dlaždice) a váha 0–255 (0 na kraji stěny, 255 dva metry a dál uvnitř), obojí s okrajem 1 m navíc.
"""
import json
import os

import cv2
import numpy as np

from spolecne import OUT, X0, Z0, vystup

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
D, MEZ, PLOCHA = 64, 47., 45
PRIRODNI, TVRDE = (0, 1, 2, 12, 15), (3, 4, 5, 6, 7, 8, 9, 11, 13, 14, 17)       # třídy povrchu podle spolecne.T (src/world.js TRIDA)


def main():
    H = np.load(OUT + "vyska.npy").astype(np.float32)
    T = np.load(OUT + "trida.npy", mmap_mode="r")[::2, ::2][:H.shape[0], :H.shape[1]].astype(int) - 1
    gx, gz = (cv2.Sobel(H, cv2.CV_32F, *d, ksize=3) / 8 for d in ((1, 0), (0, 1)))
    s = cv2.GaussianBlur(np.degrees(np.arctan(np.hypot(gx, gz))), (0, 0), .9)
    kol = np.zeros(T.shape, np.uint8)                    # drážní pozemek je i na svazích; tvrdé je jen kolejiště
    for p, *_ in vystup("vlakove_osy.pkl"):
        cv2.polylines(kol, [np.round((np.asarray(p) - (X0, Z0) - .5) * 8).astype(np.int32)], False, 1, 7, shift=3)
    tvrde = cv2.dilate(np.isin(T, TVRDE).astype(np.uint8) | kol, np.ones((3, 3), np.uint8)) > 0
    m = ((s > MEZ) & np.isin(T, PRIRODNI) & ~tvrde).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) * (~tvrde).astype(np.uint8)
    n, l, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.isin(l, np.nonzero(st[:, 4] >= PLOCHA)[0][1:] if st[0, 4] else ()).astype(np.uint8) * m
    vaha = np.clip(cv2.distanceTransform(m, cv2.DIST_L2, 5) / 2.5, 0, 1)
    m1 = cv2.dilate(m, np.ones((3, 3), np.uint8))        # kraj sítě leží pod terénem
    o, L = b"", []
    for j in range(0, H.shape[0] - 1, D):
        for i in range(0, H.shape[1] - 1, D):
            if m1[j:j + D, i:i + D].sum() < 12:
                continue
            yy, xx = (np.clip(np.arange(a - 1, a + D + 2), 0, k - 1) for a, k in ((j, H.shape[0]), (i, H.shape[1])))
            h, v, k = H[np.ix_(yy, xx)], vaha[np.ix_(yy, xx)], m1[np.ix_(yy, xx)]
            y0 = float(np.floor(h.min()))
            L.append([int(i + X0), int(j + Z0), y0, round(float(h.max()), 1), len(o)])
            o += np.round((h - y0) * 100).clip(0, 32767).astype(np.int16).tobytes() + np.where(k > 0, 1 + np.round(v * 254), 0).astype(np.uint8).tobytes()
            o += b"\0" * (-len(o) % 4)
    open(W + "skaly.bin", "wb").write(o)
    json.dump(dict(d=D, n=D + 3, t=L), open(W + "skaly.json", "w"), separators=(",", ":"))
    np.save(OUT + "skaly.npy", m)
    print("skal m2", int(m.sum()), "dlaždic", len(L), "%.1f MB" % (len(o) / 1e6))


if __name__ == "__main__":
    main()
