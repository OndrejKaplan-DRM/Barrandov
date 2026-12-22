"""Vodorovné značení z ortofota 10 cm: mapa barvy (bílá/modrá/žlutá) a hřebeny čar. Zkouška na jedné buňce."""
import sys

import cv2
import numpy as np

from kresli_plochy import orto
from spolecne import T, vystup

PX = 10            # bodů na metr


def maska(P, x0, z0, n):
    m = np.zeros((n, n), np.uint8)
    for p in P:
        r = [np.round(((np.asarray(c.coords) - (x0, z0)) * PX - .5) * 256).astype(np.int32) for c in [p.exterior, *p.interiors]]
        cv2.fillPoly(m, r, 255, cv2.LINE_8, 8)
    return m


def kontrast(im, m):
    """Poměr jasu k okolnímu asfaltu, modrost a žlutost."""
    f = im.astype(np.float32) / 255
    f = np.where(f <= .04045, f / 12.92, ((f + .055) / 1.055) ** 2.4).astype(np.float32)
    L = f @ np.float32([.1, .6, .3])
    w = (m > 0).astype(np.float32)
    # pozadí: střední jas nejbližších 2,4 m po odstranění světlých míst
    e = cv2.erode(L, np.ones((5, 5)))
    b = L.copy()
    for k in range(3):
        g = w * (L < b * 1.25 + .004) if k else w
        s = cv2.blur(g, (23, 23))
        b = cv2.blur(L * g, (23, 23)) / np.maximum(s, 1e-3)
        b = np.where(s > .02, b, e)
    c = L / np.maximum(b, .004) - 1
    cb = f / np.maximum(f.sum(2, keepdims=True), 1e-3)
    s = cv2.blur(w, (31, 31))
    pr = np.stack([cv2.blur(cb[..., q] * w, (31, 31)) / np.maximum(s, 1e-3) for q in range(3)], -1)
    dc = cb - pr
    return np.where(m > 0, c, 0), dc, L, b


def hrebeny(c, m, delka=17):
    """Odezva na tenkou světlou čáru v 36 směrech."""
    best = np.full(c.shape, -9, np.float32)
    arg = np.zeros(c.shape, np.uint8)
    c = np.clip(c, -.5, 1.2).astype(np.float32)
    n = delka + 6 | 1
    yy, xx = np.mgrid[:n, :n] - n // 2
    for k in range(36):
        a = np.pi * k / 36
        u = xx * np.cos(a) + yy * np.sin(a)
        v = -xx * np.sin(a) + yy * np.cos(a)
        w = np.clip(delka / 2 + .5 - np.abs(u), 0, 1)
        st = w * np.clip(1.3 - np.abs(v), 0, 1)
        ok = w * (np.clip(1.5 - np.abs(np.abs(v) - 4), 0, 1))
        r = cv2.filter2D(c, -1, (st / st.sum() - ok / ok.sum()).astype(np.float32))
        q = r > best
        best[q] = r[q]
        arg[q] = k
    return np.where(m > 0, best, 0), arg


if __name__ == "__main__":
    cx, cz, h = map(float, sys.argv[1:4])
    n = int(2 * h * PX)
    P = [s[2] for s in vystup("plochy.pkl") if s[0] in ("vozovka", "parkoviste") and s[2].bounds[2] > cx - h and s[2].bounds[0] < cx + h and s[2].bounds[3] > cz - h and s[2].bounds[1] < cz + h]
    m = maska(P, cx - h, cz - h, n)
    out = []
    for d in "zl":
        im = orto(cx, cz, h, n, d)
        c, dc, L, b = kontrast(im, m)
        r, a = hrebeny(c, m)
        v = np.clip(c * 200, 0, 255).astype(np.uint8)
        out.append(np.hstack([im, cv2.cvtColor(v, cv2.COLOR_GRAY2BGR), cv2.applyColorMap(np.clip(r * 500, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)]))
    cv2.imwrite(sys.argv[4], np.vstack(out), [1, 85])
