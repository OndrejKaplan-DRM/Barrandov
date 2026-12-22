"""Směrové šipky V 9a na vozovce: hledá je na snímku 5 cm podle šablon a skládá z přesných tvarů.

Tvary jsou odečtené ze snímku K Barrandovu (délka 4,85 m, dřík 0,22 → 0,15 m, hrot 0,5 × 2 m). Kandidát = kousek čáry dlouhý
1,6–5,4 m; kolem něj se ve směru jízdy tam i zpět porovná pět tvarů a prostá čárka. Výstup sipky.pkl [(x, z, dx, dz, druh, shoda)].
"""
import sys
from multiprocessing import Pool

import cv2
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import Polygon

from spolecne import uloz, vystup

DRIK = [(-.11, 0), (.11, 0), (.075, 2.9), (-.075, 2.9)]
HROT = [(-.25, 2.85), (.25, 2.85), (0, 4.85)]
ODBOC = [(.05, 1.35), (.34, 1.72), (.36, 1.62), (.46, 1.28), (.70, 1.88), (.47, 2.68), (.37, 2.12), (.05, 1.82)]
ZAHYB = [(-.075, 2.8), (.075, 2.8), (.09, 3.25), (-.02, 3.62), (-.24, 3.92), (-.29, 4.85), (-.61, 3.62), (-.33, 2.45), (-.25, 3.32), (-.13, 3.22)]


def zrcadlo(p):
    return [(-v, u) for v, u in p[::-1]]


TVARY = dict(S=[DRIK, HROT], R=[DRIK, zrcadlo(ZAHYB)], L=[DRIK, ZAHYB], SR=[DRIK, HROT, ODBOC], SL=[DRIK, HROT, zrcadlo(ODBOC)],
             LR=[DRIK, ZAHYB, zrcadlo(ZAHYB)], SLR=[DRIK, HROT, ODBOC, zrcadlo(ODBOC)])
PX = 20


def carky(L, G, w, faze):
    """Kus přerušované čáry přes celou šablonu (soupeř šipek)."""
    u = np.arange(-2 * (L + G) + faze, 6, L + G)
    return [[(-w / 2, a), (w / 2, a), (w / 2, a + L), (-w / 2, a + L)] for a in u if a + L > -.3 and a < 5.1]


def tvar(d):
    return shapely.union_all(np.array([Polygon(p).buffer(0) for p in TVARY[d]], object))


def polygon(x, z, dx, dz, d):
    """Šipka na zemi: ocas v (x, z), jízda směrem (dx, dz)."""
    d_, r = np.array([dx, dz]), np.array([-dz, dx])
    return shapely.transform(tvar(d), lambda q: np.array([x, z]) + q[:, 1:2] * d_ + q[:, 0:1] * r)


def sablona(polys, delka=5.4, sirka=1.9):
    """Obraz tvaru: řádek 0 je vpředu; kreslí se 8× jemněji a rozmaže jako letecký snímek."""
    k = 8
    h, w = int(delka * PX), int(sirka * PX)
    m = np.zeros((h * k, w * k), np.uint8)
    for p in polys:
        q = np.array([[(v + sirka / 2) * PX * k, (delka - .3 - u) * PX * k] for v, u in p])
        cv2.fillPoly(m, [np.round(q).astype(np.int32)], 255)
    return cv2.GaussianBlur(cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA), (0, 0), 1.3).astype(np.float32)


SAB = {d: sablona(p) for d, p in TVARY.items()}
SAB0 = [sablona(q) for q in (carky(L, G, w, f) for L, G, w in ((9., .01, .125), (9., .01, .25), (1.5, 1.5, .25), (1.5, 1.5, .125), (3., 1.5, .125), (3., 6., .125), (1., 1., .25), (.5, .5, .25))
        for f in np.arange(0, L + G if L < 9 else .5, .5)) if q]


def jedna(a):
    import znaceni5 as Z5
    (cx, cz), K = a
    out = []
    x0, z0, n = cx - 74, cz - 74, 148 * PX
    im = Z5.orto5(x0, z0, n)
    if not im.any():
        return out
    J = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    U, V = np.arange(8.6, -.0, -1 / PX), np.arange(-1.3, 1.3, 1 / PX)
    for p, l in K:
        t = p[-1] - p[0]
        t /= max(np.hypot(*t), 1e-6)
        for d in (t, -t):
            r = np.array([-d[1], d[0]])
            m = (p[0] + p[-1]) / 2 - d * 4.3
            P = m + U[:, None, None] * d + V[None, :, None] * r
            q = cv2.remap(J, np.float32((P[..., 0] - x0) * PX - .5), np.float32((P[..., 1] - z0) * PX - .5), cv2.INTER_LINEAR).astype(np.float32)
            nej = None
            for jm, s in SAB.items():
                c = cv2.matchTemplate(q, s, cv2.TM_CCOEFF_NORMED)
                _, v, _, w = cv2.minMaxLoc(c)
                if nej is None or v > nej[0]:
                    nej = (v, jm, w)
            v, jm, (i, j) = nej
            if v < .70:
                continue
            v0 = max(cv2.minMaxLoc(cv2.matchTemplate(q, s, cv2.TM_CCOEFF_NORMED))[1] for s in SAB0)
            if v < v0 + .06:
                continue
            u = 8.6 - (j + (5.4 - .3) * PX) / PX          # poloha ocasu ve výřezu
            w = -1.3 + (i + 1.9 / 2 * PX) / PX
            o = m + d * u + r * w
            out.append((float(o[0]), float(o[1]), float(d[0]), float(d[1]), jm, float(v)))
    return out


def main():
    K = []
    for (cx, cz, h), L in vystup("znaceni5_surove.pkl"):
        k = []
        for q in L:
            p = q["p"]
            m = p[len(p) // 2]
            if abs(m[0] - cx) > 64.5 or abs(m[1] - cz) > 64.5:
                continue
            l = float(np.hypot(*(p[-1] - p[0])))
            if 1.6 < l < 5.4 and q["s"] < .6 and (q["l2"] > max(.09, .25 * q["k"]) or q["k"] > .45):
                k.append((p, l))
        if k:
            K.append(((cx, cz), k))
    print("kandidátů", sum(len(k) for _, k in K), flush=True)
    with Pool(2) as p:
        O = [o for q in p.imap_unordered(jedna, K, chunksize=4) for o in q]
    O.sort(key=lambda o: -o[5])
    out, t = [], None
    for o in O:                                          # nejlepší v okolí vyhrává
        g = polygon(*o[:5])
        if any(abs(o[0] - q[0]) < 6 and abs(o[1] - q[1]) < 6 and g.distance(q[6]) < .25 for q in out):
            continue
        out.append((*o, g))
    out = [o[:6] for o in out]
    import collections
    print("šipek", len(out), collections.Counter(o[4] for o in out))
    uloz("sipky.pkl", out)


if __name__ == "__main__":
    if len(sys.argv) > 1:                                # ukázka tvarů
        cv2.imwrite(sys.argv[1], np.hstack([cv2.resize(s, None, fx=5, fy=5) for s in SAB.values()]))
    else:
        main()
