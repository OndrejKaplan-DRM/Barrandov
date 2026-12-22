"""Vodorovné značení silnic z ortofota 10 cm (dvě data snímkování) → čisté tvary.

python3 znaceni.py vse | python3 znaceni.py x z polovina obrázek.jpg
Výstup znaceni.pkl: seznam (druh, barva, polygon) v souřadnicích scény.
"""
import ctypes
import subprocess
import sys
import time
from multiprocessing import Pool

import cv2
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString, Polygon, box

from kresli_plochy import orto
from spolecne import BUNKA, uloz, vystup
from znaceni0 import PX, kontrast, maska

L = None
P = PT = None
OKR = 9.0


def knihovna():
    global L, P, PT
    if L is None:
        subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", "/tmp/cary%d.so" % __import__("os").getpid(), "cary.c", "-lm"])
        L = ctypes.CDLL("/tmp/cary%d.so" % __import__("os").getpid())
        f = np.ctypeslib.ndpointer(np.float32, flags="C")
        b = np.ctypeslib.ndpointer(np.uint8, flags="C")
        L.hrebeny.argtypes = [f, b, ctypes.c_int, ctypes.c_float, ctypes.c_float, f, b]
        L.sleduj.argtypes = [f, b, ctypes.c_int, ctypes.c_float, ctypes.c_float, f, ctypes.c_int, np.ctypeslib.ndpointer(np.int32, flags="C"), ctypes.c_int]
        P = np.array([s[2] for s in vystup("plochy.pkl") if s[0] in ("vozovka", "parkoviste")], object)
        PT = STRtree(P)
    return L


def odezva(c, m):
    n = len(c)
    r, t = np.zeros((n, n), np.float32), np.zeros((n, n), np.uint8)
    L.hrebeny(np.ascontiguousarray(np.clip(c, -.4, 1.3).astype(np.float32)), np.ascontiguousarray(m), n, 8, 4.2, r, t)
    return r, t


def vzorek(a, x, y):
    return cv2.remap(a, np.float32(x), np.float32(y), cv2.INTER_LINEAR)


def bunka(a):
    """Čáry v jedné oblasti: seznam slovníků (body, šířka, kontrast, barva)."""
    knihovna()
    cx, cz, h = a
    k = PT.query(box(cx - h, cz - h, cx + h, cz + h), predicate="intersects")
    if not len(k):
        return [], None
    n = int(round(2 * h * PX))
    x0, z0 = cx - h, cz - h
    m = maska(P[k], x0, z0, n)
    # u obrubníku čáry nehledat: světlý kámen by se tvářil jako značení
    mv = cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    im, C, DC, R, TT = [], [], [], [], []
    for d in "zl":
        q = orto(cx, cz, h, n, d)
        im.append(q)
        c, dc, _, _ = kontrast(q, m)
        c[~q.any(2)] = 0
        r, t = odezva(c, mv)
        C.append(c)
        DC.append(dc)
        R.append(r)
        TT.append(t)
    # neklid okolí (listí, stíny větví) snižuje důvěru v daný snímek
    klid = [np.exp(-np.maximum(cv2.blur(np.abs(r), (31, 31)) - .035, 0) * 28) for r in R]
    mx = [cv2.dilate(r, np.ones((5, 5))) for r in R]
    spol = np.minimum(mx[0], mx[1])
    sk = [np.minimum(R[i], np.maximum(spol * 1.6, R[i] * klid[i] * (.5 + .5 * np.clip(1.6 - klid[1 - i], 0, 1)))) for i in (0, 1)]
    i = sk[1] > sk[0]
    r = np.where(i, sk[1], sk[0]).astype(np.float32)
    t = np.where(i, TT[1], TT[0]).astype(np.uint8)
    B = np.zeros((400000, 2), np.float32)
    ln = np.zeros(20000, np.int32)
    nc = L.sleduj(np.ascontiguousarray(r), np.ascontiguousarray(t), n, .085, .04, B, len(B), ln, len(ln))
    out = []
    o = 0
    for q in ln[:nc]:
        p = B[o:o + q].copy()
        o += q
        p = zjemni(p, C, R, mv)
        if p is not None:
            out += p
    for q in out:
        q["p"] = q["p"] / PX + (x0 + .05, z0 + .05)
        g = 0
        for i in (0, 1):
            pp = (q["p"] - (x0 + .05, z0 + .05)) * PX
            s = np.stack([vzorek(DC[i][..., w].astype(np.float32), pp[:, 0], pp[:, 1]).mean() for w in range(3)])
            g = g + s * max(q["kk"][i], 0)
        q["dc"] = g / max(sum(max(v, 0) for v in q["kk"]), 1e-6)
    return out, (im, C, r, x0, z0)


def zjemni(p, C, R, m):
    """Přesný střed, konce, šířka; rozdělí čáru v mezerách."""
    d = np.diff(p, axis=0)
    s = np.r_[0, np.cumsum(np.linalg.norm(d, axis=1))]
    if s[-1] < 8:
        return None
    # rovnoměrné body po 1 px, prodloužené o 0,8 m na obě strany
    e0 = (p[0] - p[min(4, len(p) - 1)])
    e1 = (p[-1] - p[max(-5, -len(p))])
    e0, e1 = e0 / max(np.linalg.norm(e0), 1e-6), e1 / max(np.linalg.norm(e1), 1e-6)
    p = np.vstack([p[0] + e0 * 8, p, p[-1] + e1 * 8])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    u = np.arange(0, s[-1], 1.)
    q = np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], 1)
    for _ in range(2):
        w = min(len(q) // 2 * 2 - 1, 21)
        if w > 3:
            v = np.pad(q, ((w // 2, w // 2), (0, 0)), mode="reflect", reflect_type="odd")
            q = np.stack([np.convolve(v[:, 0], np.ones(w) / w, "valid"), np.convolve(v[:, 1], np.ones(w) / w, "valid")], 1)
        t = np.gradient(q, axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
        n = np.stack([-t[:, 1], t[:, 0]], 1)
        of = np.arange(-7, 7.01, .5)
        X = q[:, None, 0] + n[:, None, 0] * of
        Y = q[:, None, 1] + n[:, None, 1] * of
        F = [vzorek(np.clip(c, -.4, 1.3).astype(np.float32), X, Y) for c in C]
        ok = vzorek(m.astype(np.float32), X, Y).reshape(X.shape) > 100
        ri = [vzorek(r, q[:, 0], q[:, 1]).ravel() for r in R]
        i = int(np.sum(ri[1]) > np.sum(ri[0]))
        f = F[i]
        # posun na těžiště světlého pruhu
        k = np.abs(of) <= 3
        v = np.clip(f[:, k] - np.minimum(f[:, 3], f[:, -4])[:, None], 0, None)
        sh = (v * of[k]).sum(1) / np.maximum(v.sum(1), 1e-3)
        w2 = v.sum(1)
        g = np.ones(15)
        sh = np.convolve(sh * w2, g, "same") / np.maximum(np.convolve(w2, g, "same"), 1e-3)
        q = q + n * np.clip(sh, -2, 2)[:, None]
    of_ = of
    stred = np.abs(of_) <= .6
    bok = (np.abs(of_) >= 3.8) & (np.abs(of_) <= 5.4)
    kk = []
    pr = []
    for f in F:
        a = f[:, stred].mean(1)
        l_, r_ = f[:, bok & (of_ < 0)].mean(1), f[:, bok & (of_ > 0)].mean(1)
        pr.append(a - np.maximum(l_, r_))
        kk.append(float(np.percentile(pr[-1], 70)))
    if max(kk) < .035:
        return None
    a = np.maximum(pr[0], pr[1]) if min(kk) > .05 else pr[int(kk[1] > kk[0])]
    a = np.convolve(np.pad(a, 2, mode="edge"), np.ones(5) / 5, "valid")
    pl = np.percentile(a, 80)
    on = a > max(.035, pl * .45)
    # malé díry zaplnit (0,4 m), krátké úseky vyhodit
    def useky(b):
        z = np.flatnonzero(np.diff(np.r_[0, b.astype(int), 0]))
        return list(zip(z[::2], z[1::2]))
    U = []
    for x, y in useky(on):
        if U and x - U[-1][1] <= 4:
            U[-1] = (U[-1][0], y)
        else:
            U.append((x, y))
    out = []
    for x, y in U:
        if y - x < 7:
            continue
        pf = np.mean([F[i][x:y] for i in (0, 1) if kk[i] > .5 * max(kk)], (0, 1))
        dno = (pf[bok & (of_ < 0)].mean() + pf[bok & (of_ > 0)].mean()) / 2
        v = pf - dno
        c = np.argmax(np.where(np.abs(of_) < 1.6, v, -9))
        pol = v[c] / 2
        l_ = c
        while l_ > 0 and v[l_] > pol:
            l_ -= 1
        r_ = c
        while r_ < len(v) - 1 and v[r_] > pol:
            r_ += 1
        out.append(dict(p=q[x:y], s=(r_ - l_ - .5) * .5 / PX, k=float(np.median(a[x:y])), kk=[float(np.median(z[x:y])) for z in pr], ok=float(ok[x:y].mean())))
    return out


def jen_cary(c):
    return bunka(c)[0]


if __name__ == "__main__":
    t0 = time.time()
    if sys.argv[1] != "vse":
        cx, cz, h = map(float, sys.argv[1:4])
        o, (im, C, r, x0, z0) = bunka((cx, cz, h))
        k = 2
        V = [cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC) for q in im]
        for q in o:
            pp = np.round(((q["p"] - (x0, z0)) * PX * k) * 16).astype(np.int32)
            lo, hi = min(q["kk"]), max(q["kk"])
            if lo > .055 and hi > .10:
                col = (0, 255, 0) if q["s"] < .34 else (255, 255, 0)
            elif hi > .2:
                col = (0, 140, 255)
            else:
                continue
            cv2.polylines(V[1], [pp], False, col, 2, cv2.LINE_AA, 4)
        print(len(o), "čar", "%.1f s" % (time.time() - t0))
        cv2.imwrite(sys.argv[4], np.hstack(V), [1, 85])
    else:
        from spolecne import X0, X1, Z0, Z1
        C = [(i * BUNKA + 64, j * BUNKA + 64, 64 + OKR) for i in range(int(X0 // BUNKA), int(X1 // BUNKA)) for j in range(int(Z0 // BUNKA), int(Z1 // BUNKA))]
        C = [c for c in C if -1843 < c[0] < 2457 and -1228 < c[1] < 1228]
        V = []
        with Pool(2) as p:
            for n, (c, o) in enumerate(zip(C, p.imap(jen_cary, C, chunksize=2))):
                V.append((c, o))
                if n % 40 == 0:
                    print(n, len(C), len(o), "%.0f s" % (time.time() - t0), flush=True)
        uloz("znaceni_surove.pkl", V)
        print("hotovo", sum(len(o) for _, o in V), "%.0f s" % (time.time() - t0))
