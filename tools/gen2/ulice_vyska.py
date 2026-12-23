"""Vozovky srovnané jako vozovky: hladký podélný profil osy a stálý příčný sklon do 6 % místo vln výškopisu.

Výškový model má u opěrných zdí, ramp a aut na ulici vlny a schody až půl metru. Osa každé ulice dostane plynulý profil (nejmenší čtverce
s trestem za změnu sklonu, odlehlé body se nepočítají), napříč rovinu; do okolí se rozdíl ztratí na dvou metrech. Koleje se nemění.
Vstup i výstup vyska1.npy (mezi koleje.py a uzly/teren.py); původní pole zůstává ve vyska1_dmr.npy.
"""
import json
import sys

import cv2
import numpy as np
import shapely
from scipy.linalg import solveh_banded
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d, median_filter
from scipy.spatial import cKDTree

from spolecne import OUT, X0, X1, Z0, Z1, vystup

SKLON = .06                                              # největší příčný sklon


def vzorky(H, x, z):
    a, b = np.clip(np.asarray(x, float) - X0 - .5, 0, H.shape[1] - 1.001), np.clip(np.asarray(z, float) - Z0 - .5, 0, H.shape[0] - 1.001)
    i, j = a.astype(int), b.astype(int)
    f, g = a - i, b - j
    return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g


def profil(h, y0, y1, volne):
    """Hladký profil: h výšky po metru, y0 a y1 výšky v uzlech, volne = body, kterým se dá věřit (0–1)."""
    n = len(h)
    if n < 4:
        return np.linspace(y0, y1, n)
    lam = 60.
    for _ in range(5):
        w = volne.copy()
        for _ in range(6):
            W = w.copy()
            r = h.copy()
            W[0], W[-1], r[0], r[-1] = 400., 400., y0, y1
            A = np.zeros((3, n))                         # pásová matice (horní): W + lam · DᵀD druhých rozdílů
            A[2] = W
            A[2, 1:-1] += 4 * lam
            A[2, :-2] += lam
            A[2, 2:] += lam
            A[1, 1:-1] -= 2 * lam
            A[1, 2:] -= 2 * lam
            A[0, 2:] += lam
            y = solveh_banded(A, W * r)
            w = volne / (1 + ((y - h) / .10) ** 2)
        g = np.diff(y)
        if n < 7 or np.abs(g[4:] - g[:-4]).max() < .075:
            break
        lam *= 5
    return y


def maska(*druhy):
    """Čtverečky metrového rastru, jejichž střed leží na plochách daných druhů."""
    M = np.zeros((int(Z1 - Z0), int(X1 - X0)), np.uint8)
    for s in vystup("plochy.pkl"):
        if s[0] in druhy:
            cv2.fillPoly(M, [np.round((np.asarray(r.coords) - (X0 + .5, Z0 + .5)) * 16).astype(np.int32) for r in (s[2].exterior, *s[2].interiors)], 1, cv2.LINE_8, 4)
    return M


def rovina(H, m, s):
    """Vážená rovina v okolí každého bodu jen z bodů masky: (hodnota ve středu, sklon x, sklon y)."""
    g = lambda a: cv2.GaussianBlur(a, (0, 0), s)
    y, x = np.mgrid[0:H.shape[0], 0:H.shape[1]].astype(np.float64)
    w = g(m) + 1e-9
    ex, ey, eh = g(m * x) / w, g(m * y) / w, g(m * H) / w
    xx, yy, xy = g(m * x * x) / w - ex * ex, g(m * y * y) / w - ey * ey, g(m * x * y) / w - ex * ey
    xh, yh = g(m * x * H) / w - ex * eh, g(m * y * H) / w - ey * eh
    e = .4
    D = (xx + e) * (yy + e) - xy * xy
    a, b = ((yy + e) * xh - xy * yh) / D, ((xx + e) * yh - xy * xh) / D
    return eh + a * (x - ex) + b * (y - ey), a, b


def okraje(H, trat):
    """Kraj zpevněné plochy má výšku plochy, ne zahrady za zdí nebo dvora pod ní: krajní dva metry a metr za obrubníkem pokračují v rovině vnitřku.

    Metrový rastr u zdi míchá obě úrovně a obrubník se pak vlnil i o metr (ulice pod terasami zahrad, kraje parkovacích desek)."""
    M = maska("vozovka", "parkoviste", "chodnik", "zpevnena")
    uvnitr, venku = cv2.distanceTransform(M, cv2.DIST_L2, 5) - .5, cv2.distanceTransform(1 - M, cv2.DIST_L2, 5) - .5
    jadro = uvnitr > 1.9
    # jádro samo nesmí přecházet přes hranu: body daleko od místní roviny vypadnou
    r, *_ = rovina(H, jadro.astype(np.float64), 2.5)
    jadro &= np.abs(H - r) < .22
    r, a, b = rovina(H, jadro.astype(np.float64), 2.)
    d, (i, j) = distance_transform_edt(~jadro, return_indices=True)
    jj, ii = np.mgrid[0:H.shape[0], 0:H.shape[1]]
    sk = np.clip(np.hypot(a, b), 1e-6, None)
    f = np.minimum(1, .12 / sk)[i, j]                    # víc než 12 % už není příčný sklon, ale svah
    cil = r[i, j] + (a[i, j] * (ii - j) + b[i, j] * (jj - i)) * f
    v = np.where(M > 0, np.where(d <= 3.6, 1., 0), np.where(d <= 4.2, np.clip((1.7 - venku) / .8, 0, 1), 0)) * ~jadro
    v = np.where(maska("schody", "dum", "voda") > 0, 0, v) * np.clip((trat - 1.9) / 1.2, 0, 1)
    roz = cil - H
    v = np.where((np.abs(roz) < .06) | (np.abs(roz) > 3.2), 0, v)
    print("kraje: posunuto %d m2 zpevněných ploch o víc než 0,2 m, medián %.2f m" % ((np.abs(roz * v)[M > 0] > .2).sum(), np.median(np.abs(roz * v)[(M > 0) & (np.abs(roz * v) > .2)])))
    return H + roz * v


def main():
    H = np.load(OUT + "vyska1.npy").astype(np.float64)
    np.save(OUT + "vyska1_dmr.npy", H.astype(np.float32))
    J = json.load(open(OUT + "site0.json", encoding="utf-8"))
    tr = np.concatenate([np.c_[np.interp(np.arange(0, o["s"][-1]), o["s"], o["P"][:, 0]), np.interp(np.arange(0, o["s"][-1]), o["s"], o["P"][:, 1])] for o in vystup("osy.pkl").values()])
    kt = cKDTree(tr)
    V = shapely.union_all(np.array([s[2] for s in vystup("plochy.pkl") if s[0] in ("vozovka", "parkoviste")], object), grid_size=.01)
    shapely.prepare(V)
    uzly = {}
    E = []
    for e in J["edges"]:
        q = np.array([(x, -n) for x, n, *_ in e[7]], float)
        if e[10] or len(q) < 2 or not ((q[:, 0] > X0 + 9) & (q[:, 0] < X1 - 9) & (q[:, 1] > Z0 + 9) & (q[:, 1] < Z1 - 9)).all():
            continue
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        n = max(3, int(round(s[-1])) + 1)
        u = np.linspace(0, s[-1], n)
        P = np.c_[np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])]
        if shapely.contains_xy(V, P[:, 0], P[:, 1]).mean() < .6:
            continue
        t = np.gradient(P, axis=0)
        t /= np.maximum(np.hypot(*t.T)[:, None], 1e-9)
        m = np.c_[-t[:, 1], t[:, 0]]
        w = float(np.clip(e[11], 3., 16.))
        o = np.linspace(-min(1.3, w / 2 - .5), min(1.3, w / 2 - .5), 5)
        h = np.median(np.stack([vzorky(H, *(P + m * k).T) for k in o]), 0)
        E.append(dict(P=P, m=m, w=w, h=h, a=e[0], b=e[1], trat=kt.query(P)[0]))
        for k, v in ((e[0], h[:2].mean()), (e[1], h[-2:].mean())):
            uzly.setdefault(k, []).append(v)
    uzly = {k: float(np.median(v)) for k, v in uzly.items()}
    Q, T, C, W_, D_ = [], [], [], [], []
    zmena = []
    for e in E:
        volne = np.where(e["trat"] < 2.3, 60., 1.)       # na přejezdu je výška daná kolejí
        y = profil(e["h"], uzly[e["a"]], uzly[e["b"]], volne)
        k = [max(.8, e["w"] / 2 * f) for f in (.45, .65, .85)]
        c = np.median(np.stack([(vzorky(H, *(e["P"] + e["m"] * v).T) - vzorky(H, *(e["P"] - e["m"] * v).T)) / (2 * v) for v in k]), 0)
        c = np.clip(median_filter(c, min(9, len(c) | 1), mode="nearest"), -SKLON, SKLON)
        c = gaussian_filter1d(c, 3, mode="nearest")
        zmena.append(np.abs(y - e["h"]))
        Q.append(e["P"])
        T.append(y)
        C.append(c)
        W_.append(np.full(len(y), e["w"]))
        D_.append(e["m"])
    Q, T, C, W_, D_ = map(np.concatenate, (Q, T, C, W_, D_))
    k = cKDTree(Q)
    r = int(np.ceil(W_.max() / 2 + 3))
    m = np.zeros(H.shape, bool)
    b = np.unique(np.floor(Q - (X0, Z0)).astype(int), axis=0)
    for i in range(-r, r + 1):
        for j in range(-r, r + 1):
            if i * i + j * j <= r * r:
                m[np.clip(b[:, 1] + j, 0, H.shape[0] - 1), np.clip(b[:, 0] + i, 0, H.shape[1] - 1)] = True
    jj, ii = np.nonzero(m)
    p = np.c_[ii + X0 + .5, jj + Z0 + .5]
    d, q = k.query(p, k=3)
    w = 1 / (d + .3) ** 2
    e = np.stack([((p - Q[q[:, a]]) * D_[q[:, a]]).sum(1) for a in range(3)], 1)
    cil = ((T[q] + C[q] * np.clip(e, -9, 9)) * w).sum(1) / w.sum(1)
    pol = W_[q[:, 0]] / 2
    v = np.clip((pol + 2.4 - d[:, 0]) / 2.1, 0, 1)
    v = v * v * (3 - 2 * v)
    roz = cil - H[jj, ii]
    v *= np.clip((1.5 - np.abs(roz)) / .5, 0, 1)         # větší rozdíl = opěrná zeď nebo jiná úroveň, tam ruce pryč
    v *= np.clip((kt.query(p)[0] - 1.9) / 1.2, 0, 1)
    F, G = np.zeros(H.shape, np.float32), np.zeros(H.shape, np.float32)
    F[jj, ii], G[jj, ii] = v * roz, v
    Fs, Gs = gaussian_filter(F, 1.), gaussian_filter(G, 1.)
    dl = np.where(G > 0, Fs / np.maximum(Gs, 1e-3) * G, 0)
    sit = np.zeros(H.shape, np.uint8)
    i, j = np.floor(tr - (X0, Z0)).astype(int).T
    m = (i >= 0) & (j >= 0) & (i < H.shape[1]) & (j < H.shape[0])
    sit[j[m], i[m]] = 1
    np.save(OUT + "vyska1.npy", okraje(H + dl, cv2.distanceTransform(1 - sit, cv2.DIST_L2, 5)).astype(np.float32))
    z = np.concatenate(zmena)
    print("ulic", len(E), "km %.1f" % (len(Q) / 1000), "posun osy medián %.3f, 95 %% %.2f, max %.2f m" % (np.median(z), np.percentile(z, 95), z.max()), "bodů s posunem přes 5 cm", int((np.abs(dl) > .05).sum()))


if __name__ == "__main__":
    sys.exit(main())
