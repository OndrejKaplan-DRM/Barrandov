"""Stromy a keře z výškového modelu: výška korun = DMP − DMR mimo domy a mosty, místní maxima, průměr koruny, jehličnan × listnáč podle ortofota.

Výstup ve formátu aplikace: stromy.bin (jednotlivé stromy v obci), okolni.bin (les a krajina, dávky), kere.bin.
"""
import json
import os
import pickle
import sys

import cv2
import numpy as np
import shapely
from shapely import STRtree

from spolecne import DATA, OUT, T, X0, X1, Z0, Z1, nacti, scena, uloz_json, vystup

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
W = "/home/claude/barrandov/web/data/"
AX, AZ = -2304., -1792.
LANA = [(449., -112., 14.)]                              # pylon a závěsy lávky: ve výškovém modelu vypadají jako koruna


def dal(maska):
    """Vzdálenost (body) k nejbližšímu místu, kde maska platí."""
    return cv2.distanceTransform((~maska).astype(np.uint8), cv2.DIST_L2, 5)


def nejblizsi(maska):
    """Vzdálenost a index (řádek, sloupec) nejbližšího místa, kde maska platí."""
    d, l = cv2.distanceTransformWithLabels((~maska).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    j, i = np.nonzero(maska)
    k = np.zeros(l.max() + 1, np.int64)
    k[l[j, i]] = j * maska.shape[1] + i
    return d, l, k


def main():
    P_ = np.load(DATA + "vysky_dmp_05m.npy", mmap_mode="r")
    R_ = np.load(DATA + "vysky_dmr_1m.npy", mmap_mode="r")
    i0, j0 = int((X0 - AX) * 2), int((Z0 - AZ) * 2)
    w, h = int(X1 - X0) * 2, int(Z1 - Z0) * 2
    P = np.asarray(P_[j0:j0 + h, i0:i0 + w], np.float32)
    D = cv2.resize(np.asarray(R_[j0 // 2:(j0 + h) // 2, i0 // 2:(i0 + w) // 2], np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
    C = P - D
    tr = np.load(OUT + "trida.npy")[:h, :w] - 1
    # domy, mosty a okolí drátů pryč
    m = np.zeros((h, w), np.uint8)
    f = lambda c: np.round((np.asarray(c)[:, :2] - (X0, Z0)) * 2 * 16 - 8).astype(np.int32)
    for p in vystup("plochy0.pkl"):                      # pohled shora: i mostovky, jejichž výška by jinak vypadala jako koruna
        if p[0] in ("dum", "stavba"):
            for g in shapely.get_parts(p[2]):
                cv2.fillPoly(m, [f(g.exterior.coords)], 1, 8, 4)
    with open(OUT + "uzly/reseni.pkl", "rb") as q:        # mostovky přesně, i ty, které technická mapa vede jako silnici
        for r in pickle.load(q)["mosty"]:
            for g in shapely.get_parts(r["mostovka"].buffer(.6)):
                cv2.fillPoly(m, [f(g.exterior.coords)], 1, 8, 4)
    for x, z, r in LANA:
        cv2.circle(m, (int((x - X0) * 2), int((z - Z0) * 2)), int(r * 2), 1, -1)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    C[m > 0] = 0
    C[tr == T["voda"]] = 0
    C = np.clip(C, 0, 42)
    # sloupy, lampy a auta: vysoké jen v pár bodech
    C2 = cv2.morphologyEx(C, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    G = cv2.GaussianBlur(C2, (0, 0), 1.1)
    voz = np.isin(tr, [T["vozovka"], T["parkoviste"], T["trat"]])
    les = tr == T["les"]
    # místní maxima s oknem podle výšky
    M = np.zeros((h, w), bool)
    for lo, hi, r in ((2.6, 6, 2), (6, 11, 3), (11, 17, 5), (17, 25, 7), (25, 50, 8)):
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        M |= (G >= cv2.dilate(G, k) - 1e-6) & (G >= lo) & (G < hi)
    n, L, _, c = cv2.connectedComponentsWithStats(M.astype(np.uint8), connectivity=8, ltype=cv2.CV_32S)
    j, i = c[1:, 1].round().astype(int), c[1:, 0].round().astype(int)
    del L, M
    v = np.maximum(G[j, i], C2[j, i])
    # průměr koruny: plocha povodí nad polovinou výšky
    zn = np.zeros((h, w), bool)
    zn[j, i] = True
    d, l, k = nejblizsi(zn)
    q = np.zeros(h * w, np.int32)
    q[j * w + i] = np.arange(1, len(i) + 1)
    kdo = q[k][l]
    del l, q, zn
    ok = (G > .45 * np.r_[0, v].astype(np.float32)[kdo]) & (d < 14)
    A = np.bincount(kdo[ok], minlength=len(i) + 1)[1:] * .25
    r = np.clip(np.sqrt(A / np.pi), .7, 7.5)
    # v lese jen každý, který má odstup; na vozovce jen koruna z kraje
    x, z = X0 + (i + .5) / 2, Z0 + (j + .5) / 2
    ny = voz[j, i] & (v < 5) | (A < 1.4)
    x, z, v, r, les_, i, j = (q[~ny] for q in (x, z, v, r, les[j, i], i, j))
    # kmen nesmí stát na vozovce: posunout do nejbližší zeleně nebo chodníku (do 3,5 m)
    del kdo, ok
    zak = voz | (m > 0)
    d2, l, k = nejblizsi(~zak)
    na = zak[j, i]
    ix = k[l[j, i]]
    x = np.where(na, X0 + (ix % w + .5) / 2, x)
    z = np.where(na, Z0 + (ix // w + .5) / 2, z)
    je = ~na | (d2[j, i] / 2 < 3.5)
    del l, d2
    x, z, v, r, les_, i, j = (q[je] for q in (x, z, v, r, les_, i, j))
    # jehličnan: v jarním snímku tmavě zelená koruna
    con = np.zeros(len(x), bool)
    zel = np.zeros(len(x), np.float32)
    for a in range(21):
        for b in range(12):
            im = cv2.imread(DATA + "orto10/z_%d_%d.jpg" % (a, b))
            if im is None:
                continue
            ox, oz = -1843.2 + 204.8 * a, -1228.8 + 204.8 * b
            s = np.flatnonzero((x >= ox) & (x < ox + 204.8) & (z >= oz) & (z < oz + 204.8))
            if not len(s):
                continue
            g = cv2.resize(im, (512, 512), interpolation=cv2.INTER_AREA).astype(np.float32)
            g = cv2.GaussianBlur(g, (0, 0), 1.6)
            q = g[np.clip(((z[s] - oz) * 2.5).astype(int), 0, 511), np.clip(((x[s] - ox) * 2.5).astype(int), 0, 511)]
            B_, G_, R_c = q.T
            jas = q.mean(1)
            con[s] = (G_ > R_c * 1.03) & (jas < 88) & (jas > 22) & (G_ > B_ * 1.02) & (v[s] / np.maximum(r[s], .5) > 2.1)
            zel[s] = np.clip((G_ - R_c) / (jas + 8) * 3 + .4, 0, 1)
    print("stromů", len(x), "v lese", int(les_.sum()), "jehličnanů", int(con.sum()), "výška med %.1f, koruna %.1f m" % (np.median(v), np.median(r)))
    # rozdělení: v obci a kolem cest jednotlivě, hluboký les a krajina do dávek
    cesty = np.isin(tr, [T["vozovka"], T["chodnik"], T["parkoviste"], T["trat"], T["dum"]])
    dc = dal(cesty)[j, i] / 2
    mesto = (np.abs(x - 0) < 1150) & (z > -700) & (z < 760)
    bl = mesto & (~les_ | (dc < 45)) | ~les_ & (dc < 22)
    rng = np.random.default_rng(4)
    rid = ~les_ | (dc < 30) | (rng.random(len(x)) < np.clip(r / 2.6, .3, 1))
    H = np.load(OUT + "vyska.npy", mmap_mode="r")
    s = np.flatnonzero(bl)
    b = np.zeros(len(s), dtype=[("x", "<i2"), ("n", "<i2"), ("h", "u1"), ("r", "u1"), ("k", "u1"), ("t", "u1")])
    b["x"], b["n"] = np.round(x[s] * 10), np.round(-z[s] * 10)
    b["h"], b["r"] = np.clip(np.round(v[s] * 8), 16, 255), np.clip(np.round(r[s] * 20), 0, 255)
    b["k"], b["t"] = con[s], np.round(zel[s] * 255)
    b.tofile(W + "stromy.bin")
    s = np.flatnonzero(~bl & rid)
    # za hranicí oblasti zůstávají stromy z první verze
    import os
    zal = OUT + "okolni_v1.bin"
    if not os.path.exists(zal):
        open(zal, "wb").write(open(W + "okolni.bin", "rb").read())
    dt = [("x", "<i2"), ("n", "<i2"), ("y", "<i2"), ("h", "u1"), ("r", "u1")]
    o1 = np.fromfile(zal, dt)
    ox, oz = o1["x"] / 10., -o1["n"] / 10.
    o1 = o1[(ox < X0) | (ox > X1) | (oz < Z0) | (oz > Z1)]
    o = np.zeros(len(s), dt)
    o["x"], o["n"] = np.round(x[s] * 10), np.round(-z[s] * 10)
    o["y"] = np.round(np.asarray(H)[np.clip((z[s] - Z0).astype(int), 0, H.shape[0] - 1), np.clip((x[s] - X0).astype(int), 0, H.shape[1] - 1)] * 50)
    o["h"], o["r"] = np.clip(np.round(v[s] * 6), 0, 254) // 2 * 2 + con[s], np.clip(np.round(r[s] * 20), 0, 255)
    o1["h"] = o1["h"] // 2 * 2 + (rng.random(len(o1)) < .13)
    o = np.concatenate([o, o1])
    o.tofile(W + "okolni.bin")
    # keře a živé ploty: souvislé plochy 0,5–2,4 m
    kd = dal(tr == T["dum"]) / 2
    K = ((C2 > 1.0) | (C2 > .6) & (kd < 13)) & (C2 < 2.8) & ~cesty & (tr != T["pole"]) & (cv2.dilate((C2 > 3).astype(np.uint8), np.ones((3, 3), np.uint8)) == 0)
    K = cv2.morphologyEx(K.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    k = np.zeros_like(K)
    kj, ki = np.nonzero(K)
    pr = rng.permutation(len(kj))
    obs = np.zeros((h // 2 + 1, w // 2 + 1), bool)
    vy = []
    for q in pr:                                         # řídké rovnoměrné rozmístění, nejvýš jeden keř na metr
        a, e = kj[q] // 2, ki[q] // 2
        if not obs[a, e]:
            obs[a, e] = True
            vy.append(q)
    kj, ki = kj[vy], ki[vy]
    dcc = dal(cesty)[kj, ki] / 2
    kx, kz, kv = X0 + (ki + rng.random(len(ki))) / 2, Z0 + (kj + rng.random(len(kj))) / 2, C2[kj, ki]
    s = (dcc < 26) & (dcc > np.maximum(.25, .4 * kv)) & (rng.random(len(kx)) < np.where(dcc < 9, .75, .35))    # koruna keře nesahá přes chodník
    b = np.zeros(int(s.sum()), dtype=[("x", "<i2"), ("n", "<i2"), ("h", "u1"), ("t", "u1")])
    b["x"], b["n"], b["h"], b["t"] = np.round(kx[s] * 10), np.round(-kz[s] * 10), np.clip(np.round(kv[s] * 100), 50, 255), rng.integers(0, 256, int(s.sum()))
    b.tofile(W + "kere.bin")
    uloz_json("pocty_stromy.json", dict(stromy=int(bl.sum()) + len(o), kere=len(b)))
    print("jednotlivě", int(bl.sum()), "v dávkách", len(o), "keřů", len(b))


if __name__ == "__main__":
    sys.exit(main())
