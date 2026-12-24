"""Zaparkovaná auta (v2/auta0.bin → web/data/auta.bin): jen na zpevněném povrchu, k tomu auta na střechách garáží z ortofota.

Snímek je srovnaný do delší osy garáže, 20 bodů na metr, střed 800 × 800; řádky (x, y, délka m, barva), svisle stojící auta.
"""
import json
import os
import shutil
import struct

import cv2
import numpy as np
import shapely

from spolecne import OUT, T, X0, Z0, vystup

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
B = dict(bila=(232, 232, 230), strib=(178, 184, 188), seda=(112, 116, 120), tmava=(52, 56, 62), cerna=(24, 26, 30), cervena=(196, 40, 34), modra=(48, 84, 150), svmodra=(128, 158, 190), zelena=(48, 128, 70), tzel=(28, 52, 48), hneda=(74, 58, 54), bezova=(206, 200, 184), oranz=(220, 92, 34), tmodra=(28, 38, 62))
AUTA = {
    "garaz:60611510": (82.55467515283111, [
        (268, 708, 4.3, "bila"), (323, 706, 4.8, "bila"), (375, 715, 4.0, "svmodra"), (599, 707, 3.8, "cervena"), (764, 702, 4.0, "svmodra"), (812, 700, 3.7, "cervena"), (862, 704, 4.1, "cervena"), (918, 716, 4.3, "seda"), (970, 716, 4.4, "hneda"),
        (1120, 702, 4.1, "tmava"), (1175, 703, 4.5, "seda"), (1230, 700, 3.7, "bila"), (1280, 703, 4.0, "zelena"), (1384, 701, 4.6, "cervena"),
        (268, 967, 4.7, "bezova"), (321, 974, 4.3, "tmodra"), (375, 968, 3.9, "cervena"), (432, 967, 5.0, "bila"), (486, 968, 4.5, "hneda"), (590, 964, 4.7, "bila"), (643, 966, 4.5, "strib"), (742, 966, 4.6, "cervena"), (793, 961, 4.7, "bila"),
        (907, 963, 5.6, "bila"), (955, 966, 4.7, "strib"), (1052, 968, 4.7, "tmodra"), (1103, 965, 3.9, "cervena"), (1147, 966, 4.0, "cervena"), (1223, 963, 4.3, "cerna"), (1278, 967, 4.3, "cervena")], [(697, 833, 4.9, "cervena")]),
    "garaz:60611412": (-94.15339872195368, [
        (192, 708, 4.7, "bila"), (250, 697, 4.0, "tzel"), (355, 687, 4.5, "bila"), (405, 687, 4.6, "bila"), (452, 685, 4.7, "tmava"), (503, 675, 3.8, "tmodra"), (563, 681, 4.6, "bila"), (617, 673, 3.6, "bila"), (668, 668, 4.2, "oranz"), (727, 672, 4.7, "tmava"),
        (788, 668, 4.1, "tmodra"), (846, 657, 4.1, "seda"), (970, 656, 4.5, "cervena"), (1024, 654, 4.4, "modra"), (1071, 649, 4.3, "bila"), (1133, 644, 5.0, "bila"), (1190, 647, 6.0, "bila"),
        (212, 943, 4.6, "cervena"), (288, 945, 4.4, "bila"), (338, 948, 4.4, "tzel"), (490, 945, 3.5, "cerna"), (538, 937, 4.6, "tmava"), (862, 908, 4.7, "strib"), (917, 908, 4.6, "cervena"), (1017, 905, 4.7, "bila"), (1140, 905, 4.6, "tmava"),
        (1190, 892, 4.4, "cervena"), (1248, 895, 4.5, "seda"), (1300, 888, 4.8, "strib"), (1361, 895, 4.2, "bila")], [(1388, 790, 4.2, "cervena")])}


def main():
    if not os.path.exists(OUT + "auta0.bin"):
        shutil.copy(W + "auta.bin", OUT + "auta0.bin")
    U = {u["id"]: shapely.from_wkt(u["obrys"]) for u in json.load(open(OUT + "uzly/uzly.json", encoding="utf-8")) if u["id"] in AUTA}
    A = np.fromfile(OUT + "auta0.bin", np.dtype([("x", "<i2"), ("n", "<i2"), ("a", "u1"), ("l", "u1"), ("w", "u1"), ("c", "u1", 3)]))
    tr = np.load(OUT + "trida.npy", mmap_mode="r")
    x, z, a, q = A["x"] / 10., -A["n"] / 10., A["a"] / 255 * 2 * np.pi, A["l"] / 40.
    mekko = np.zeros(len(A))
    for u, v in ((1, .8), (1, -.8), (-1, .8), (-1, -.8), (0, 0)):
        i, j = x + np.cos(a) * q * u + np.sin(a) * v, z - np.sin(a) * q * u + np.cos(a) * v
        t = tr[np.clip(((j - Z0) * 2).astype(int), 0, tr.shape[0] - 1), np.clip(((i - X0) * 2).astype(int), 0, tr.shape[1] - 1)]
        mekko += np.isin(t, [T[k] + 1 for k in ("trava", "les", "pole", "hriste", "dum", "voda", "piskoviste")])
    print("aut mimo zpevněný povrch vynecháno", int((mekko >= 3).sum()))
    if os.path.exists(OUT + "stani.pkl"):                # auta v řadách srovnat do stání (stani.py)
        for i, (p, d) in vystup("stani.pkl").items():
            A["x"][i], A["n"][i] = round(p[0] * 10), round(-p[1] * 10)
            A["a"][i] = int(round(np.arctan2(-d[1], d[0]) % (2 * np.pi) / (2 * np.pi) * 255))
    if os.path.exists(OUT + "laky.npy"):                 # skutečné laky místo barvy ze snímku (laky.py)
        A["c"] = np.load(OUT + "laky.npy")
    out = [A[mekko < 3].tobytes()]
    n = 0
    for k, (uhel, svisle, podel) in AUTA.items():
        c = shapely.get_coordinates(U[k].minimum_rotated_rectangle)[:4].mean(0)
        Mi = cv2.invertAffineTransform(cv2.getRotationMatrix2D((800, 800), uhel, 1.))
        for L, d in ((svisle, (0, 1)), (podel, (1, 0))):
            e = Mi[:, :2] @ np.array(d, float)
            for i, (x, y, delka, b) in enumerate(L):
                p = (Mi @ np.array([x, y, 1.]) - 800) / 20 + c
                a = np.arctan2(-e[1], e[0]) % (2 * np.pi)
                out.append(struct.pack("<hhBBBBBB", int(round(p[0] * 10)), int(round(-p[1] * 10)), int(a / (2 * np.pi) * 255), int(delka * 20), 36, *B[b]))
                n += 1
    open(W + "auta.bin", "wb").write(b"".join(out))
    print("aut na střechách", n, "celkem", sum(map(len, out)) // 10)


if __name__ == "__main__":
    main()
