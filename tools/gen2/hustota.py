"""Kolik lidí bývá v kterém místě: podle bytů, obchodů, škol a zastávek do zhruba 150 m. Podle toho chodí lidé po chodnících (src/walkers.js).

Volá domy_uvnitr.py. Výstup web/data/hustota.json: {x0, z0, k, w, h, d: [0–100 po řádcích]}; 100 = střed sídliště.
"""
import json

import numpy as np
from scipy.ndimage import gaussian_filter

from spolecne import X0, X1, Z0, Z1

W = "/home/claude/barrandov/web/data/"
K = 64
VAHY = {"Bytový dům": 0, "Rodinný dům": 1.2, "Rekreační chata": .3, "Garáž": 0, "Kůlna": 0, "Zahradní domek": 0, "Základní škola": 160, "Mateřská škola": 50, "Škola": 120, "Supermarket": 160,
        "Obchody a služby": 60, "Poliklinika": 90, "Kanceláře": 40, "Občanská vybavenost": 50}


def uloz(D, out):
    w, h = int((X1 - X0) // K), int((Z1 - Z0) // K)
    M = np.zeros((h, w))

    def pricti(x, z, v):
        i, j = int((z - Z0) // K), int((x - X0) // K)
        if 0 <= i < h and 0 <= j < w:
            M[i, j] += v
    for b, r in out.items():
        p = D[int(b)] if int(b) in D else None
        if p is None:
            continue
        d = r.get("d", {})
        v = VAHY.get(r["t"], 2)
        if d.get("bytu"):                                # stavební objekt bývá delší než jedna sekce: byty nejvýš podle vlastní plochy
            v = min(d["bytu"], p.area * max(d.get("podlazi", 4), 1) * .8 / 62 + 1)
        c = p.centroid
        pricti(c.x, c.y, v + 25 * len(d.get("sluzby", ())))
    for z in json.load(open(W + "tram.json", encoding="utf-8"))["paths"].values():
        s = np.r_[0, np.cumsum(np.hypot(np.diff(z["x"]), np.diff(z["n"])))]
        for u in z.get("stops", ()):
            pricti(np.interp(u, s, z["x"]), -np.interp(u, s, z["n"]), 60)
    M = gaussian_filter(M, 130 / K, mode="constant")
    M = np.clip(M / np.percentile(M[M > M.max() * .1], 92), 0, 1)
    json.dump(dict(x0=X0, z0=Z0, k=K, w=w, h=h, d=(M * 100).round().astype(int).ravel().tolist()), open(W + "hustota.json", "w"), separators=(",", ":"))
    for jm, x, z in (("střed", -250, 50), ("Hlubočepy", 1186, -839), ("Slivenec", -1629, 892), ("Holyně", -1130, 320), ("Štěpařská", -20, -420), ("údolí", -600, -880), ("vilová", 700, -300)):
        print(jm, int(100 * M[int((z - Z0) // K), int((x - X0) // K)]), end="  ")
    print()
