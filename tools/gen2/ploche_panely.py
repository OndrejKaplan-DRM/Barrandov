"""Sluneční panely na plochých střechách ze snímku 5 cm: modročerné obdélníky ve více stejných řadách jednoho směru.

python3 ploche_panely.py  → ploche_panely.pkl [(x, z, y střechy, ex, ez, délka řady, hloubka řady, dům)]; kreslí stresni_okna.py (třída StresniOkna)
Stín výlezu nebo atiky je také tmavý a modrý, ale nemá uvnitř mřížku rámů a není jich několik stejných vedle sebe.
"""
import os
import sys
from collections import defaultdict
from multiprocessing import Pool

import cv2
import numpy as np
import shapely

from spolecne import OUT, uloz, vystup

PX, VSE = .05, bool(os.environ.get("VSE"))
VYCHOD, SEVER = 1236., -1530.                            # kam sahá snímek 5 cm
RUCNE = {165613, 160800, 880003, 900033, 900043}         # obchodní dům má řady v dominanty.py; otvory v pergole školy; rozestavěné domy
AX, AZ = -2304., -1792.
# Hledání našlo 44 střech, 15 z nich omylem (stín atiky, světlík, technika, stavba); potvrzené okem 23. 12. 2026. Jiná střecha = znovu spustit s VSE=1 a prohlédnout.
OVERENE = {900002, 332749, 170483, 174041, 332711, 170325, 173096, 163046, 329386, 800170, 160964, 171878, 172534, 173275, 171710, 329388, 332738, 800002, 158941,
           900009, 178619, 178312, 177702, 162266, 159540, 163950, 800172, 800129}


def natoceni(g, m):
    """Převažující směr hran v obraze (stupně, modulo pravý úhel) a jak výrazný je (podíl gradientu do 4° od něj)."""
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    s = np.hypot(gx, gy) * (m > 0)
    k = s > 40
    if k.sum() < 200:
        return 0., 0.
    u = np.degrees(np.arctan2(gy[k], gx[k])) % 90
    h = np.histogram(u, 180, (0, 90), weights=s[k])[0]
    h3 = np.convolve(np.r_[h[-8:], h, h[:8]], np.ones(17), "valid")
    j = int(np.convolve(np.r_[h[-2:], h, h[:2]], np.ones(5), "valid").argmax())
    return (j + .5) / 2, float(h3[j] / h.sum())


def rady(t):
    """Obdélníky po spojení modulů podél řádků obrazu: (střed, šířka, výška, plocha, vyplnění) v metrech."""
    q = cv2.morphologyEx(cv2.morphologyEx(t, cv2.MORPH_CLOSE, np.ones((3, 13), np.uint8)), cv2.MORPH_OPEN, np.ones((9, 17), np.uint8))
    nc, _, st, ce = cv2.connectedComponentsWithStats(q)
    st, ce = st[1:], ce[1:]
    w, h, s = st[:, 2] * PX, st[:, 3] * PX, st[:, 4] * PX * PX
    k = (s > 1.) & (s < 420) & (s > .62 * w * h) & (h > .7) & (w > 1.4)
    return ce[k], w[k], h[k], s[k]


def najdi(a):
    (b, y), P = a
    from znaceni5 import orto5
    x0, z0, x1, z1 = P.bounds
    n = int(max(x1 - x0, z1 - z0) / PX) + 2
    im = orto5(x0, z0, n) if n < 4000 else None
    if im is None:
        return []
    m = np.zeros(im.shape[:2], np.uint8)
    for g in shapely.get_parts(P):
        cv2.fillPoly(m, [np.round((np.asarray(g.exterior.coords) - (x0, z0)) / PX).astype(np.int32)], 1)
    u, jist = natoceni(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32), m)
    if jist < .16:
        return []
    r = int(n * 1.42) + 2                                # narovnat podle hran
    M = cv2.getRotationMatrix2D((n / 2, n / 2), u, 1.)
    M[:, 2] += (r - n) / 2
    v, m = cv2.warpAffine(im, M, (r, r), flags=cv2.INTER_LINEAR).astype(np.int16), cv2.warpAffine(m, M, (r, r), flags=cv2.INTER_NEAREST) > 0
    jas, modra = v.max(2), v[..., 0] - v[..., 2]
    svetla = np.percentile(jas[m], 78)                   # střecha sama; panely mohou krýt i víc než polovinu
    kryt = m & (jas > .92 * svetla)
    nadech = float(np.median(modra[kryt])) if kryt.any() else 0.
    t = (m & (jas < min(.76 * svetla, 138)) & (modra > max(0, min(nadech + 3, 8)))).astype(np.uint8)
    A, B = rady(t), rady(t.T)
    stih = lambda q: float((q[3] * np.minimum(q[1] / q[2], 8)).sum())
    svisle = stih(B) > stih(A)
    ce, w, h, s = B if svisle else A
    jiste = b in OVERENE                                 # elektrárna potvrzená okem: stačí i jedna řada
    if len(w) < (1 if jiste else 3):
        return []
    if svisle:
        ce = ce[:, ::-1]
    # mřížka rámů: uvnitř panelu se jas po metru střídá, ve stínu je klid
    L = cv2.GaussianBlur(jas.astype(np.float32), (0, 0), 1.)
    mr = np.array([np.percentile(q, 92) - np.percentile(q, 25) for c, a_, b_ in zip(ce, w, h) for dx, dy in (((b_, a_) if svisle else (a_, b_)),)
                   for q in (L[max(0, int(c[1] - dy * 9)):int(c[1] + dy * 9) + 1, max(0, int(c[0] - dx * 9)):int(c[0] + dx * 9) + 1],)])
    # elektrárna = víc řad téže hloubky (nebo násobku), stíny výlezů a atik mají každý jinou
    hm = h[np.array([s[np.abs(h - x) < .20 * x].sum() for x in h]).argmax()]
    nas = np.maximum(1, np.round(h / hm))
    k = (np.abs(h / hm - nas) < .24) & (mr > 9)
    if k.sum() < 3 or s[k].sum() < 12 or s[k].sum() < .5 * s.sum():
        if not jiste:
            return []
        k = (mr > 9) & (h < 9)
    soused = np.array([((np.hypot(*(ce - c).T) * PX < (np.hypot(w, h) + np.hypot(a_, b_)) / 2 + 2.5) & k).sum() for c, a_, b_ in zip(ce, w, h)])
    Mi = cv2.invertAffineTransform(M)
    c = (np.c_[ce, np.ones(len(ce))] @ Mi.T + .5) * PX + (x0, z0)
    p, q = np.array([[r / 2, r / 2, 1.], [r / 2 + (not svisle), r / 2 + svisle, 1.]]) @ Mi.T       # směr řady ve scéně
    e = (q - p) / np.hypot(*(q - p))
    return [(round(float(c[i, 0]), 2), round(float(c[i, 1]), 2), float(y), round(float(e[0]), 4), round(float(e[1]), 4), round(float(w[i]), 2), round(float(h[i]), 2), int(b))
            for i in np.flatnonzero(k & ((soused > 1) | jiste))]


def main():
    R, zem = defaultdict(list), np.load(OUT + "dmr_dnes.npy", mmap_mode="r")
    for p, y, b, *_ in vystup("budovy.pkl")["strechy"]:
        c = p.centroid
        if c.x < VYCHOD and c.y > SEVER and (b in OVERENE or VSE and b not in RUCNE) and y - float(zem[int(c.y - AZ), int(c.x - AX)]) + 300 > 2.5:
            R[b, round(y, 1)].append(p)
    U = []
    for k, L in R.items():
        P = shapely.union_all(L, grid_size=.01).buffer(-.7)
        if P.area > 60:
            U.append((k, P))
    with Pool(2) as p:
        o = [q for V in p.imap(najdi, U, chunksize=8) for q in V]
    uloz("ploche_panely.pkl", o)
    s = defaultdict(float)
    for q in o:
        s[q[7]] += q[5] * q[6]
    print("plochých střech", len(U), "s panely", len(s), "řad", len(o), "%.0f m2" % sum(s.values()), sorted(((round(v), b) for b, v in s.items()), reverse=True)[:30])


if __name__ == "__main__":
    sys.exit(main())
