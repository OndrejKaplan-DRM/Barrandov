"""Výškové pole 1 m: hladké zpevněné plochy, zachované zdi, plynulý přechod do trávníku, srovnání pod kolejemi.

Výstup vyska.npy (float32, výška − 300 m; řádek 0 = nejmenší z) a trida.npy (0,5 m).
"""
import ctypes
import json
import subprocess
import time

import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt

from spolecne import OUT, T, X0, X1, Z0, Z1, vystup

t0 = time.time()
VX, VZ = -2304.0, -1792.0


def rastr(S, krok=.5):
    W, H = int((X1 - X0) / krok), int((Z1 - Z0) / krok)
    a = np.zeros((H, W), np.uint8)
    for t, k, p in sorted(S, key=lambda q: -q[2].area):
        r = [np.round(((np.asarray(c.coords) - (X0, Z0)) / krok - .5) * 256).astype(np.int32) for c in [p.exterior, *p.interiors]]
        cv2.fillPoly(a, r, T[t] + 1, cv2.LINE_8, 8)
    return a


def main():
    S = vystup("plochy.pkl")
    a = rastr(S)
    np.save(OUT + "trida.npy", a)
    print("třídy", a.shape, "nevyplněno", int((a == 0).sum()), "%.0f s" % (time.time() - t0))
    d = np.load(OUT + "dmr_dnes.npy")                    # výškopis opravený o dnešní stav (teren_dnes.py)
    i, j = int(X0 - VX), int(Z0 - VZ)
    W, H = int(X1 - X0), int(Z1 - Z0)
    d = (d[j:j + H, i:i + W] - 300).astype(np.float32)
    assert np.isfinite(d).all()
    c = a[1::2, 1::2]
    zp = np.isin(c, [T[t] + 1 for t in ("vozovka", "chodnik", "parkoviste", "zpevnena", "trat", "hriste")])
    g = np.where(zp, 1, 2).astype(np.uint8)
    subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", "/tmp/vyska.so", "vyska.c", "-lm"])
    L = ctypes.CDLL("/tmp/vyska.so")
    F = np.ctypeslib.ndpointer(np.float32, flags="C")
    L.rovina.argtypes = [F, np.ctypeslib.ndpointer(np.uint8, flags="C"), ctypes.c_int, ctypes.c_int, F, F, F]
    o = np.zeros_like(d)
    L.rovina(d, g, W, H, np.float32([0, 7, 3.2]), np.float32([0, .30, .35]), o)
    print("rovina %.0f s" % (time.time() - t0), "změna silnic", np.percentile(np.abs(o - d)[zp], [50, 90, 99]).round(3))
    o2 = np.zeros_like(d)
    L.rovina(o, g, W, H, np.float32([0, 5, 2]), np.float32([0, .25, .30]), o2)
    # přechod do trávníku: rozdíl na hraně zpevněné plochy se do 3 m rozplyne
    dist, (jj, ii) = distance_transform_edt(~zp, return_indices=True)
    vol = np.zeros_like(d)                      # výška trávníku protažená pod hranu
    k = (g == 2).astype(np.float32)
    vol = cv2.GaussianBlur(o2 * k, (0, 0), 1.2) / np.maximum(cv2.GaussianBlur(k, (0, 0), 1.2), 1e-4)
    roz = np.where(zp & (cv2.GaussianBlur(k, (0, 0), 1.2) > .02), o2 - vol, 0)
    roz = np.clip(roz, -.45, .45)
    t = np.clip(1 - dist / 3.2, 0, 1)
    h = np.where(zp, o2, o2 + roz[jj, ii] * t * t * (3 - 2 * t))
    import strisky
    h = strisky.srovnej(h, X0, Z0)
    np.save(OUT + "vyska0.npy", h.astype(np.float32))
    print("hotovo", h.shape, float(h.min()), float(h.max()), "%.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
