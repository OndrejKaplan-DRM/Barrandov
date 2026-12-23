"""1. krok fasád: složí patra všech stěn a stejné sekce spojí do typů (i zrcadlově). Výstup fasady1.pkl."""
import glob
import pickle
import sys
import time
from multiprocessing import Pool

import cv2
import numpy as np

import fasada as F
from fasada import LW, RES
from spolecne import DATA, uloz


def popis(b, i, s, P, vis):
    """Složená patra jedné stěny pro porovnání s ostatními, nebo None."""
    r = F.rozbor(s, P)
    if r is None:
        return None
    M, D, mad = r["M"], r["D"], r["mad"]
    Lm = np.maximum(M @ LW, .02)
    roz = np.abs(np.log(np.maximum(M, .01)) - np.log(np.maximum(r["zed"], .01))[None]).mean(2)
    f = np.clip(roz * 1.3, 0, 1) + np.clip(mad / Lm * 1.2, 0, .8) + np.clip((r["dz"] - D - .06) * 1.5, 0, .8)
    return dict(b=b, i=i, P=P, W=r["W"], n=r["n"], K=r["K"], vis=float(vis), area=float(s["area"]), f=f.astype(np.float16), M=M.astype(np.float16),
                D=(D - r["dz"]).astype(np.float16), mad=(mad / Lm).astype(np.float16), zed=r["zed"].astype(np.float16))


def dum(fn):
    b = int(fn.split("/")[-1][:-4])
    if b >= 890000:                                      # předsazená průčelí čte fasady5.py
        return []
    w = pickle.load(open(fn, "rb"))
    w2 = pickle.load(open(DATA + "fas2/%d.pkl" % b, "rb"))
    P = F.perioda(w2)
    out = []
    for i, s in enumerate(w["walls"]):
        z = w2["walls"][i]
        if not P or s["area"] < 25 or s["z1"] - s["z0"] < 2.4:
            continue
        s, m = F.srovnej(s)                              # zeď mimo rovinu modelu by jinak vypadala jako neviditelná
        vis = z.get("vis", 0)
        if m:
            d = F.okna.load(s)[1]
            vis = float(((d > -2.2) & (d < .55)).mean())
        if vis < .25 or z.get("hid") and not m:
            continue
        q = popis(b, i, s, P, vis)
        if q:
            out.append(q)
    return out


def norm(f):
    g = cv2.GaussianBlur(f.astype(np.float32), (0, 0), 1.2)
    g = g - g.mean()
    return g / max(np.linalg.norm(g), 1e-6)


def posuny(a, b):
    """Nejlepší svislý posun vzoru b vůči a (cyklicky): NCC, posun."""
    fa, fb = np.fft.rfft(a, axis=0), np.fft.rfft(b, axis=0)
    c = np.fft.irfft((fa * np.conj(fb)).sum(1), a.shape[0])
    k = int(np.argmax(c))
    return float(c[k]), k


def spoj(L):
    """Stejné sekce (i zrcadlové) do typů: [dict(n, W, g, cl=[(stěna, zrcadlo, posun, shoda)])]."""
    por = sorted(range(len(L)), key=lambda i: -(min(L[i]["K"], 9) * L[i]["vis"] * min(L[i]["W"], 260) ** .5))
    T = []
    for i in por:
        s = L[i]
        g = cv2.resize(norm(s["f"]), (max(8, s["W"] // 2), s["n"]), interpolation=cv2.INTER_AREA)
        best = (0, None)
        if s["W"] * RES > 5 and s["K"] >= 3:
            for j, t in enumerate(T):
                if t["n"] != s["n"] or abs(t["W"] - s["W"]) > 5:
                    continue
                q = cv2.resize(g, (t["g"].shape[1], s["n"]))
                q /= max(np.linalg.norm(q), 1e-6)
                for z in (0, 1):
                    c, k = posuny(t["g"] / max(np.linalg.norm(t["g"]), 1e-6), q[:, ::-1] if z else q)
                    if c > best[0]:
                        best = (c, j, z, k)
        if best[1] is not None and best[0] > .52:
            c, j, z, k = best
            t = T[j]
            q = cv2.resize(g, (t["g"].shape[1], s["n"]))
            q = np.roll(q[:, ::-1] if z else q, k, 0)
            t["g"] += q / max(np.linalg.norm(q), 1e-6) * min(s["K"], 9) * s["vis"]
            t["cl"].append((i, z, k, c))
        else:
            T.append(dict(n=s["n"], W=s["W"], g=g / max(np.linalg.norm(g), 1e-6) * min(s["K"], 9) * s["vis"], cl=[(i, 0, 0, 1.)]))
    return T


def main():
    t0 = time.time()
    L = []
    with Pool(2) as p:
        for o in p.imap_unordered(dum, sorted(glob.glob(DATA + "fas/*.pkl")), chunksize=8):
            L += o
    print("stěn", len(L), "%.0f s" % (time.time() - t0), flush=True)
    T = spoj(L)
    v = sorted((len(t["cl"]) for t in T), reverse=True)
    print("typů", len(T), "velikosti", v[:30], "samotných", sum(q == 1 for q in v), "%.0f s" % (time.time() - t0))
    uloz("fasady1.pkl", (L, [dict(n=t["n"], W=t["W"], cl=t["cl"]) for t in T]))


if __name__ == "__main__":
    sys.exit(main())
