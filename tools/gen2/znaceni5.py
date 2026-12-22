"""Vodorovné značení z mimovegetačního snímku po 5 cm (březen 2025, bez listí): středy, konce, skutečná šířka a barva čar.

python3 znaceni5.py vse | python3 znaceni5.py zmeny (jen buňky, kde se od minula změnila vozovka) | python3 znaceni5.py x z polovina obrázek.jpg
Proti znaceni.py (10 cm, dvě data) měří šířku 12,5 × 25 × 50 cm podle TP 133 a vidí i slabé čáry pod korunami. Výstup znaceni5_surove.pkl.
"""
import ctypes
import os
import subprocess
import sys
import time
from multiprocessing import Pool

import cv2
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import box

from kresli_plochy import orto
from spolecne import BUNKA, DATA, uloz, vystup

PX = 20
S5, X05, Z05 = 204.8, -2048., -1433.6                    # dlaždice data/orto5/d_i_j.jpg (tools/sondy/dl_orto5.py)
L = P = PT = None
OKR = 6.


def videne(soubor="plochy0.pkl"):
    """Vozovky, které jsou na snímku opravdu vidět: pohled shora bez mostovek."""
    import json

    from spolecne import OUT
    M = [shapely.from_wkt(u["obrys"]).buffer(.3) for u in json.load(open(OUT + "uzly/uzly.json", encoding="utf-8")) if u["druh"] in ("most", "zakryte", "tunel")]
    t = STRtree(np.array(M, object))
    o = []
    for k, _, p in vystup(soubor):
        if k in ("vozovka", "parkoviste"):
            i = t.query(p, predicate="intersects")
            q = p if not len(i) else shapely.difference(p, shapely.union_all(np.array([M[j] for j in i], object)))
            o += [g for g in shapely.get_parts(q) if g.geom_type == "Polygon" and g.area > .5]
    return np.array(o, object)


def knihovna():
    global L, P, PT
    if L is None:
        so = "/tmp/cary%d.so" % os.getpid()
        subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", so, os.path.join(os.path.dirname(os.path.abspath(__file__)), "cary.c"), "-lm"])
        L = ctypes.CDLL(so)
        f = np.ctypeslib.ndpointer(np.float32, flags="C")
        b = np.ctypeslib.ndpointer(np.uint8, flags="C")
        L.hrebeny.argtypes = [f, b, ctypes.c_int, ctypes.c_float, ctypes.c_float, f, b]
        L.sleduj.argtypes = [f, b, ctypes.c_int, ctypes.c_float, ctypes.c_float, f, ctypes.c_int, np.ctypeslib.ndpointer(np.int32, flags="C"), ctypes.c_int]
        P = videne()
        PT = STRtree(P)
    return L


_dl = {}


def orto5(x0, z0, n):
    o = np.zeros((n, n, 3), np.uint8)
    a0, b0 = int(round((x0 - X05) * PX)), int(round((z0 - Z05) * PX))
    for i in range(a0 // 4096, (a0 + n - 1) // 4096 + 1):
        for j in range(b0 // 4096, (b0 + n - 1) // 4096 + 1):
            f = DATA + "orto5/d_%d_%d.jpg" % (i, j)
            if f not in _dl:
                if len(_dl) > 5:
                    _dl.pop(next(iter(_dl)))
                _dl[f] = cv2.imread(f) if os.path.exists(f) else None
            im = _dl[f]
            if im is None:
                continue
            u0, u1, v0, v1 = max(a0, i * 4096), min(a0 + n, i * 4096 + 4096), max(b0, j * 4096), min(b0 + n, j * 4096 + 4096)
            o[v0 - b0:v1 - b0, u0 - a0:u1 - a0] = im[v0 - j * 4096:v1 - j * 4096, u0 - i * 4096:u1 - i * 4096]
    return o


def maska(Q, x0, z0, n):
    m = np.zeros((n, n), np.uint8)
    for p in Q:
        r = [np.round(((np.asarray(c.coords)[:, :2] - (x0, z0)) * PX - .5) * 256).astype(np.int32) for c in [p.exterior, *p.interiors]]
        cv2.fillPoly(m, r, 255, cv2.LINE_8, 8)
    return m


def kontrast(im, m, o=47, o2=61):
    f = (im.astype(np.float32) / 255) ** 2.2
    J = f @ np.float32([.1, .6, .3])
    w = (m > 0).astype(np.float32)
    b = J.copy()
    for k in range(3):                                   # pozadí: jas asfaltu v okolí 2,4 m bez světlých míst
        g = w * (J < b * 1.22 + .004) if k else w
        s = cv2.blur(g, (o, o))
        b = np.where(s > .02, cv2.blur(J * g, (o, o)) / np.maximum(s, 1e-3), J)
    cb = f / np.maximum(f.sum(2, keepdims=True), 1e-3)
    s = cv2.blur(w, (o2, o2))
    pr = np.stack([cv2.blur(cb[..., q] * w, (o2, o2)) / np.maximum(s, 1e-3) for q in range(3)], -1)
    return np.where(m > 0, J / np.maximum(b, .012) - 1, 0).astype(np.float32), (cb - pr).astype(np.float32)


def vz(a, x, y):
    """Bilineární vzorek přímo z pole (remap by pokaždé kopíroval celý obraz)."""
    x, y = np.clip(x, 0, a.shape[1] - 1.01), np.clip(y, 0, a.shape[0] - 1.01)
    i, j = x.astype(np.int32), y.astype(np.int32)
    f, g = (x - i).astype(np.float32), (y - j).astype(np.float32)
    if a.ndim == 3:
        f, g = f[..., None], g[..., None]
    return (a[j, i] * (1 - f) + a[j, i + 1] * f) * (1 - g) + (a[j + 1, i] * (1 - f) + a[j + 1, i + 1] * f) * g


def useky(b):
    z = np.flatnonzero(np.diff(np.r_[0, b.astype(int), 0]))
    return list(zip(z[::2], z[1::2]))


def zjemni(p, c, m):
    """Přesný střed, konce a šířka; rozdělí čáru v mezerách."""
    if np.linalg.norm(np.diff(p, axis=0), axis=1).sum() < 7:
        return []
    e0, e1 = p[0] - p[min(6, len(p) - 1)], p[-1] - p[max(-7, -len(p))]
    e0, e1 = e0 / max(np.linalg.norm(e0), 1e-6), e1 / max(np.linalg.norm(e1), 1e-6)
    p = np.vstack([p[0] + e0 * 14, p, p[-1] + e1 * 14])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    u = np.arange(0, s[-1], 1.)
    q = np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], 1)
    of = np.arange(-15, 15.01, .5)
    for _ in range(3):
        w = min(len(q) // 2 * 2 - 1, 31)
        if w > 3:
            v = np.pad(q, ((w // 2, w // 2), (0, 0)), mode="reflect", reflect_type="odd")
            q = np.stack([np.convolve(v[:, i], np.ones(w) / w, "valid") for i in (0, 1)], 1)
        t = np.gradient(q, axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
        n = np.stack([-t[:, 1], t[:, 0]], 1)
        F = vz(c, q[:, None, 0] + n[:, None, 0] * of, q[:, None, 1] + n[:, None, 1] * of)
        k = np.abs(of) <= 7
        v = np.clip(F[:, k] - np.minimum(F[:, 6:12].mean(1), F[:, -12:-6].mean(1))[:, None] - .03, 0, None)
        w2 = v.sum(1)
        g = np.ones(21)
        sh = np.convolve((v * of[k]).sum(1), g, "same") / np.maximum(np.convolve(w2, g, "same"), 1e-3)
        q = q + n * np.clip(sh, -3, 3)[:, None]
    a = F[:, np.abs(of) <= 1.].mean(1) - np.maximum(F[:, (of < -9) & (of > -13)].mean(1), F[:, (of > 9) & (of < 13)].mean(1))
    a = np.convolve(np.pad(a, 2, mode="edge"), np.ones(5) / 5, "valid")
    pl = np.percentile(a, 80)
    if pl < .06:
        return []
    U = []
    for x, y in useky(a > max(.05, pl * .5)):
        if U and x - U[-1][1] <= 3:
            U[-1] = (U[-1][0], y)
        else:
            U.append((x, y))
    o = []
    for x, y in U:
        if y - x < 8:
            continue
        pf = np.median(F[x:y], 0)
        v = pf - (np.median(pf[(of < -9)]) + np.median(pf[(of > 9)])) / 2
        i = int(np.argmax(np.where(np.abs(of) < 3, v, -9)))
        h = v[max(0, i - 2):i + 3].mean() / 2
        l, r = i, i
        while l > 0 and v[l] > h:
            l -= 1
        while r < len(v) - 1 and v[r] > h:
            r += 1
        fl = l + (h - v[l]) / max(v[l + 1] - v[l], 1e-6)
        fr = r - (h - v[r]) / max(v[r - 1] - v[r], 1e-6)
        ok = m[np.clip(q[x:y, 1] + .5, 0, m.shape[0] - 1).astype(int), np.clip(q[x:y, 0] + .5, 0, m.shape[1] - 1).astype(int)] > 100
        o.append(dict(p=q[x:y], s=float((fr - fl) * .5 / PX), k=float(np.median(a[x:y])), ok=float(ok.mean()), rovn=float(np.std(a[x:y]) / max(np.median(a[x:y]), 1e-3))))
    return o


def bunka(a):
    knihovna()
    cx, cz, h = a
    k = PT.query(box(cx - h, cz - h, cx + h, cz + h), predicate="intersects")
    if not len(k):
        return [], None
    n, x0, z0 = int(round(2 * h * PX)), cx - h, cz - h
    m = maska(P[k], x0, z0, n)
    im = orto5(x0, z0, n)
    if not im.any():
        return [], None
    mv = cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    c, dc = kontrast(im, m)
    c[~im.any(2)] = 0
    r, t = np.zeros((n, n), np.float32), np.zeros((n, n), np.uint8)
    cv = cv2.GaussianBlur(np.clip(c, -.4, 1.6), (3, 3), 0)
    L.hrebeny(np.ascontiguousarray(cv), np.ascontiguousarray(mv), n, 12, 5.5, r, t)
    B, ln = np.zeros((600000, 2), np.float32), np.zeros(30000, np.int32)
    nc = L.sleduj(r, t, n, .10, .05, B, len(B), ln, len(ln))
    out, o = [], 0
    for q in ln[:nc]:
        out += zjemni(B[o:o + q].copy(), cv, mv)
        o += q
    n2 = n // 2                                          # druhé datum: léto 2024 po 10 cm; auta a stíny jsou jinde, barva zůstává
    im2 = orto(cx, cz, h, n2, "l")
    c2 = kontrast(im2, cv2.resize(m, (n2, n2), interpolation=cv2.INTER_NEAREST), 23, 31)[0] if im2.any() else None
    of = np.arange(-9, 9.1, 1.)
    for q in out:
        pp = q["p"]
        q["dc"] = vz(dc, pp[:, 0], pp[:, 1]).mean(0)
        q["l2"] = 0.
        if c2 is not None:
            r_ = pp[::4] / 2
            t_ = np.gradient(r_, axis=0) if len(r_) > 1 else np.array([[1., 0.]])
            t_ /= np.maximum(np.linalg.norm(t_, axis=1, keepdims=True), 1e-6)
            pf = np.clip(vz(c2, r_[:, None, 0] - t_[:, None, 1] * of, r_[:, None, 1] + t_[:, None, 0] * of), -.4, 1.6)
            v_ = pf[:, 4:-4] - np.maximum(pf[:, :-8], pf[:, 8:])          # střed proti 0,4 m vedle na obou stranách, posun do ±0,3 m
            q["l2"] = float(np.median(v_, 0)[2:-2].max())
        q["p"] = pp / PX + (x0 + .025, z0 + .025)
    return out, (im, x0, z0)


def jen_cary(c):
    return bunka(c)[0]


if __name__ == "__main__":
    t0 = time.time()
    if sys.argv[1] not in ("vse", "zmeny"):
        cx, cz, h = map(float, sys.argv[1:4])
        o, (im, x0, z0) = bunka((cx, cz, h))
        v = im.copy()
        for q in o:
            col = (60, 220, 60) if q["s"] < .19 else (255, 200, 0) if q["s"] < .37 else (0, 120, 255)
            cv2.polylines(v, [np.round((q["p"] - (x0, z0)) * PX * 16).astype(np.int32)], False, col, 1, cv2.LINE_AA, 4)
        s = np.array([q["s"] for q in o])
        print(len(o), "čar", "%.1f s" % (time.time() - t0), "šířky", np.histogram(s, [0, .1, .15, .2, .25, .3, .35, .4, .5, .6, 1])[0])
        cv2.imwrite(sys.argv[4], np.hstack([im, v]), [1, 85])
    else:
        from spolecne import X0, X1, Z0, Z1
        C = [(i * BUNKA + 64, j * BUNKA + 64, 64 + OKR) for i in range(int(X0 // BUNKA), int(X1 // BUNKA)) for j in range(int(Z0 // BUNKA), int(Z1 // BUNKA))]
        V, nova = [], videne()
        if sys.argv[1] == "zmeny":
            stara = vystup("znaceni5_vozovka.pkl")
            ts, tn = STRtree(stara), STRtree(nova)

            def kus(P, t, b):
                q = t.query(b, predicate="intersects")
                return shapely.union_all(shapely.make_valid(shapely.clip_by_rect(P[q], *b.bounds))) if len(q) else shapely.Polygon()
            D = [box(c[0] - c[2], c[1] - c[2], c[0] + c[2], c[1] + c[2]) for c in C]
            ruzne = [shapely.symmetric_difference(kus(stara, ts, b), kus(nova, tn, b)).area > 8 for b in D]
            V = [v for v in vystup("znaceni5_surove.pkl") if not ruzne[C.index(v[0])]]
            C = [c for c, r in zip(C, ruzne) if r]
            print("změněných buněk", len(C), "%.0f s" % (time.time() - t0), flush=True)
        with Pool(2) as p:
            for n, (c, o) in enumerate(zip(C, p.imap(jen_cary, C, chunksize=4))):
                V.append((c, o))
                if n % 60 == 0:
                    print(n, len(C), len(o), "%.0f s" % (time.time() - t0), flush=True)
        uloz("znaceni5_surove.pkl", V)
        uloz("znaceni5_vozovka.pkl", nova)
        print("hotovo", sum(len(o) for _, o in V), "%.0f s" % (time.time() - t0))
