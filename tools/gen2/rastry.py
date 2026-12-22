"""Rastry pro aplikaci: výšky 2 m, třídy 1 m, viditelnost oblohy 2 m, popis oblasti."""
import ctypes
import json
import os
import subprocess

import cv2
import numpy as np

from spolecne import DATA, OUT, T, X0, X1, Z0, Z1

W = "/home/claude/barrandov/web/data/"


def dsm():
    """Povrch s domy (bez stromů) v síti 1 m oblasti; výška − 300."""
    H = np.load(OUT + "vyska.npy")
    a = np.load(OUT + "trida.npy")[1::2, 1::2]
    fn = DATA + "vysky_dmp_05m.npy"
    if not os.path.exists(fn):
        return H, H
    d = np.load(fn, mmap_mode="r")
    x, z = int((X0 + 2304) * 2), int((Z0 + 1792) * 2)
    d = np.asarray(d[z:z + 2 * H.shape[0], x:x + 2 * H.shape[1]], np.float32)
    d = np.nan_to_num(cv2.resize(d, (H.shape[1], H.shape[0]), interpolation=cv2.INTER_AREA) - 300, nan=-999)
    m = cv2.erode((a == T["dum"] + 1).astype(np.uint8), np.ones((3, 3)))
    d = cv2.medianBlur(d, 5)
    v = np.where(m > 0, np.maximum(d, H), H)
    v = np.where(a == T["dum"] + 1, np.maximum(v, cv2.dilate(np.where(m > 0, v, -999).astype(np.float32), np.ones((3, 3)))), v)
    return np.where(v < -900, H, v).astype(np.float32), H


def main():
    H = np.load(OUT + "vyska.npy")
    P = np.pad(H, 1, mode="edge")
    c = (P[:-1, :-1] + P[1:, :-1] + P[:-1, 1:] + P[1:, 1:]) / 4            # rohy metrové sítě
    g = c[::2, ::2]
    q = np.round((g + 50) / .02).astype(np.int64)
    d = q.copy()
    d[:, 1:] = np.diff(q, axis=1)
    d[1:, 0] = np.diff(q[:, 0])
    d[0, 0] = q[0, 0]
    assert np.abs(d).max() < 32768
    d.astype(np.int16).tofile(W + "vyska.bin")
    a = np.load(OUT + "trida.npy")[1::2, 1::2]
    cv2.imwrite(W + "tridy.webp", a * 8, [cv2.IMWRITE_WEBP_QUALITY, 101])
    S, G = dsm()
    subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", "/tmp/obzor.so", "obzor.c", "-lm"])
    L = ctypes.CDLL("/tmp/obzor.so")
    F = np.ctypeslib.ndpointer(np.float32, flags="C")
    L.obzor.argtypes = [F, F, ctypes.c_int, ctypes.c_int, ctypes.c_float, ctypes.c_float, F]
    h2 = cv2.resize(S, (S.shape[1] // 2, S.shape[0] // 2), interpolation=cv2.INTER_AREA)
    g2 = cv2.resize(G, (S.shape[1] // 2, S.shape[0] // 2), interpolation=cv2.INTER_AREA)
    o = np.zeros_like(h2)
    L.obzor(np.ascontiguousarray(h2), np.ascontiguousarray(g2), h2.shape[1], h2.shape[0], 2, 90, o)
    # pod domy převzít hodnotu z okolí, ať se nepropisuje ven
    m = (cv2.resize((a == T["dum"] + 1).astype(np.float32), (h2.shape[1], h2.shape[0]), interpolation=cv2.INTER_AREA) < .3).astype(np.float32)
    n = cv2.GaussianBlur(o * m, (0, 0), 1.2) / np.maximum(cv2.GaussianBlur(m, (0, 0), 1.2), 1e-3)
    o = np.where(m > 0, o, n)
    cv2.imwrite(W + "obloha.webp", np.round(np.clip(o, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88])
    json.dump(dict(x0=X0, z0=Z0, w=X1 - X0, h=Z1 - Z0, tw=g.shape[1], th=g.shape[0]), open(W + "oblast.json", "w"))
    print("výšky", g.shape, "obloha", np.percentile(o, [1, 10, 50, 90]).round(2), [(f, os.path.getsize(W + f) // 1024) for f in ("vyska.bin", "tridy.webp", "obloha.webp")])


if __name__ == "__main__":
    main()
