"""Vývoz povrchu: hrubá úroveň najednou, podrobnější po blocích 2×2 buněk; odstín země z ortofota."""
import base64
import glob
import gzip
import json
import os
import re
import struct
import sys

import cv2
import numpy as np

from spolecne import BUNKA, DATA, OUT, T, X0, X1, Z0, Z1

W = "/home/claude/barrandov/web/data/"


def zz(d):
    """Rozdíly modulo 65536 → kladná čísla (znaménko v nejnižším bitu)."""
    d = ((d.astype(np.int64) + 32768) & 65535) - 32768
    return ((d << 1) ^ (d >> 63)) & 65535


def dva(a):
    a = a.astype(np.uint16)
    return (a & 255).astype(np.uint8).tobytes() + (a >> 8).astype(np.uint8).tobytes()


def zabal(V, I):
    """Vrcholy (x, y, z, materiál, natočení, nx, nz, staničení v ulici) a trojúhelníky → rozdílově uložený blok."""
    I = I.reshape(-1).astype(np.int64)
    # vrcholy přečíslovat podle prvního použití
    u, prv = np.unique(I, return_index=True)
    por = u[np.argsort(prv)]
    inv = np.full(len(V), -1, np.int64)
    inv[por] = np.arange(len(por))
    V, I = V[por], inv[I]
    o = struct.pack("<II", len(V), len(I) // 3)
    if V.shape[1] < 8:                                   # buňka za krajem ulic ze staršího výpočtu
        V = np.c_[V, np.zeros(len(V), V.dtype)]
    x = np.clip(V[:, 0], 0, 65535)
    y = np.clip(V[:, 1] + 32768, 0, 65535)
    z = np.clip(V[:, 2], 0, 65535)
    for a in (x, y, z, V[:, 7]):
        o += dva(zz(np.diff(a, prepend=0)))
    for a in (V[:, 5], V[:, 6], V[:, 3], V[:, 4] - 128):
        o += (np.diff(a, prepend=0) & 255).astype(np.uint8).tobytes()
    hw = np.r_[0, np.maximum.accumulate(I)[:-1] + 1]
    hw[0] = 0
    d = hw - I
    assert d.min() >= 0 and d.max() < 65536, (d.min(), d.max())
    return o + dva(d)


def sklad(jmeno, polozky):
    """Balíček: 1. řádek JSON {jméno: [od, délka]}, dál base64(gzip) za sebou."""
    h, t = {}, []
    o = 0
    for n, b in polozky:
        s = base64.b64encode(gzip.compress(b, 9, mtime=0)).decode()
        h[n] = [o, len(s)]
        t.append(s)
        o += len(s)
    with open(W + jmeno + ".txt", "w") as f:
        f.write(json.dumps(h, separators=(",", ":")) + "\n" + "".join(t))
    return o


def odstin():
    """Místní odstín země vůči průměru své třídy (1 m na bod), bez stínů, aut a stromů."""
    a = np.load(OUT + "trida.npy")
    H, Wd = a.shape
    S = np.zeros((H, Wd, 3), np.float32)
    N = np.zeros((H, Wd), np.float32)
    sk = [[T["vozovka"], T["parkoviste"]], [T["chodnik"]], [T["zpevnena"], T["stavba"]], [T["trava"], T["pole"]], [T["les"]], [T["hriste"]], [T["trat"], T["zeleznice"]]]
    g = np.zeros((H, Wd), np.uint8)
    for k, q in enumerate(sk):
        g[np.isin(a, [t + 1 for t in q])] = k + 1
    zdroje = [(DATA + "orto10/l_%d_%d.jpg", 1.), (DATA + "orto10/z_%d_%d.jpg", 1.)]
    for vz, vaha in zdroje:
        I = np.zeros((H, Wd, 3), np.uint8)
        for i in range(21):
            for j in range(12):
                q = cv2.imread(vz % (i, j))
                if q is None:
                    continue
                q = cv2.resize(q, None, fx=.2, fy=.2, interpolation=cv2.INTER_AREA)
                x, y = int(round((-1843.2 + 204.8 * i - X0) * 2)), int(round((-1228.8 + 204.8 * j - Z0) * 2))
                h_, w_ = q.shape[:2]
                xa, ya = max(x, 0), max(y, 0)
                xb, yb = min(x + w_, Wd), min(y + h_, H)
                if xa < xb and ya < yb:
                    I[ya:yb, xa:xb] = q[ya - y:yb - y, xa - x:xb - x]
        f = I.astype(np.float32) / 255
        f = np.where(f <= .04045, f / 12.92, ((f + .055) / 1.055) ** 2.4).astype(np.float32)
        L = f @ np.float32([.1, .6, .3])
        for k in range(1, len(sk) + 1):
            m = (g == k) & (L > .002)
            if not m.any():
                continue
            # medián osluněné části: horní polovina rozdělení
            v = L[m]
            med = np.median(v[v > np.percentile(v, 45)])
            lo, hi = (.62, 1.7) if k in (1, 2, 3) else (.45, 2.2)
            ok = m & (L > med * lo) & (L < med * hi)
            ok &= cv2.erode(ok.astype(np.uint8), np.ones((3, 3))) > 0
            st = np.array([np.median(f[..., c][ok]) for c in range(3)])
            S[ok] += f[ok] / st * vaha
            N[ok] += vaha
            print(vz[-14:], k, "osluněno %.2f" % (ok.sum() / m.sum()), "medián", st[::-1].round(3), flush=True)
    out = np.ones((H // 2, Wd // 2, 3), np.float32)
    for k in range(1, len(sk) + 1):
        w = ((g == k) & (N > 0)).astype(np.float32)
        q = np.where((g == k)[..., None], S / np.maximum(N, 1e-6)[..., None], 0) * w[..., None]
        num, den = np.zeros_like(out), np.zeros(out.shape[:2], np.float32)
        w2 = cv2.resize(w, (Wd // 2, H // 2), interpolation=cv2.INTER_AREA)
        q2 = cv2.resize(q, (Wd // 2, H // 2), interpolation=cv2.INTER_AREA)
        for s, v in ((.7, 1.), (2.5, .05), (9, .002), (40, 1e-5)):
            num += cv2.GaussianBlur(q2, (0, 0), s) * v
            den += cv2.GaussianBlur(w2, (0, 0), s) * v
        r = num / np.maximum(den, 1e-9)[..., None]
        me = (g[::2, ::2] == k) | (g[1::2, 1::2] == k)
        out[me] = r[me]
    out = np.clip(np.nan_to_num(out, nan=1.), .5, 1.9)
    cv2.imwrite(W + "odstin.webp", np.round(np.clip(out * 127.5, 0, 255)).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 82])
    print("odstín", out.shape, os.path.getsize(W + "odstin.webp") // 1024, "kB")


def main():
    F = sorted(glob.glob(OUT + "tin/*.npz"))
    b2, bun, bl = b"", [], {}
    for f in F:
        i, j = map(int, re.search(r"(-?\d+)_(-?\d+)\.npz", f).groups())
        z = np.load(f)
        if "v2" not in z:
            continue
        v = z["v2"]
        bun.append([i, j, len(b2), round(v[:, 1].min() / 200, 2), round(v[:, 1].max() / 200, 2)])
        b2 += zabal(v, z["i2"])
        P = bl.setdefault((i >> 1, j >> 1), [])
        for l in (1, 0):
            if "v%d" % l in z:
                P.append(("t%d_%d_%d" % (l, i, j), zabal(z["v%d" % l], z["i%d" % l])))
    s = base64.b64encode(gzip.compress(b2, 9, mtime=0))
    open(W + "povrch2.bin.txt", "wb").write(s)
    json.dump(dict(bunky=bun, x0=X0, z0=Z0, x1=X1, z1=Z1), open(W + "povrch.json", "w"))
    v = [sklad("p_%d_%d" % k, p) for k, p in bl.items()]
    print("buněk", len(bun), "hrubá úroveň %.1f MB, bloky %d: %.1f MB, největší %.0f kB" % (len(s) / 1e6, len(v), sum(v) / 1e6, max(v) / 1e3))


if __name__ == "__main__":
    if "odstin" in sys.argv:
        odstin()
    if "tin" in sys.argv:
        main()
