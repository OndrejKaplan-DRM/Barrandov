"""Nezateplené paneláky poznané ze snímků štítů: spáry mezi panely jsou přetmelené světlým pruhem a na stěně bez oken dělají pravidelnou mříž.

Řádky mříže mají rozteč patra (2,8 m), sloupce šířku panelu (1,8 nebo 2,4 m). Výstup spary.pkl: {dům: (rozteč svislých spár, síla)}; styl stěn podle něj volí budovy.py.
"""
import glob
import os
import pickle
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from scipy.signal import find_peaks

from spolecne import DATA, uloz, vystup


def profil(g, m, osa):
    """Relativní jas řádků nebo sloupců proti okolí 70 cm; None, když je stěna většinou zakrytá."""
    n = m.sum(osa)
    ok = n > .35 * m.shape[osa]
    if ok.sum() < 40:
        return None
    p = np.where(m, g, 0).sum(osa) / np.maximum(n, 1)
    p = np.interp(np.arange(len(p)), np.flatnonzero(ok), p[ok]).astype(np.float32)
    z = cv2.GaussianBlur(p.reshape(1, -1), (0, 0), 9).ravel()
    return np.where(ok, (p - z) / np.maximum(z, 8), 0)


def mriz(im, res=.08):
    """(řad, rozteč řad, sloupců, rozteč sloupců, síla) světlých čar na snímku stěny."""
    g = im.max(2).astype(np.float32)
    m = cv2.erode((g > 14).astype(np.uint8), np.ones((5, 5))) > 0
    o, sila = [], []
    for osa in (1, 0):
        p = profil(g, m, osa)
        if p is None:
            return None
        k, v = find_peaks(p, prominence=.028, width=(0, 5))
        o += [len(k), float(np.median(np.diff(k)) * res) if len(k) > 1 else 0.]
        sila += v["prominences"].tolist()
    return (*o, float(np.median(sila)) if sila else 0.)


def jeden(a):
    f, I = a
    W = pickle.load(open(f, "rb"))["walls"]
    o = []
    for i in (q for q in I if q < len(W)):               # vyšší čísla jsou ručně přidané stěny a vodorovné díly
        w = W[i]
        if w["z1"] - w["z0"] < 9 or w["u1"] - w["u0"] < 5:
            continue
        im = cv2.imdecode(np.frombuffer(bytes(w["im"]) if not isinstance(w["im"], np.ndarray) else w["im"], np.uint8), cv2.IMREAD_COLOR)
        r = None if im is None else mriz(im, w.get("res", .08) or .08)
        if r and r[0] >= 4 and 2.68 < r[1] < 2.9 and (r[2] >= 2 and 1.5 < r[3] < 5.2 or r[2] < 2 and r[4] < .09):      # silné řádky bez sloupců dělají okna
            o.append((int(os.path.basename(f)[:-4]), i, r))
    return o


def main():
    S = {}
    for (k, i), r in vystup("fasady3.pkl").items():      # jen stěny bez oken a lodžií
        if not len(r["okna"]) and not len(r["lod"]):
            S.setdefault(k, []).append(i)
    F = [(f, S[int(os.path.basename(f)[:-4])]) for f in glob.glob(DATA + "fas/*.pkl") if int(os.path.basename(f)[:-4]) in S]
    with Pool(2) as p:
        A = [q for o in p.imap_unordered(jeden, F, 8) for q in o]
    out = {}
    for k, i, r in A:
        if r[4] > out.get(k, (0, 0))[1]:
            out[k] = (round(r[3], 2), round(r[4], 3))
    uloz("spary.pkl", out)
    print("stěn s mříží spár", len(A), "domů", len(out), sorted(out)[:60])


if __name__ == "__main__":
    sys.exit(main())
