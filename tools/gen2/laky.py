"""Laky zaparkovaných aut (v2/auta0.bin + snímek 5 cm → v2/laky.npy): barva střechy a kapoty dělená barvou země hned vedle vozu.

Auto ve stínu domu je na snímku modré, i když je bílé nebo šedé. Vozovka vedle něj je ve stejném světle, takže podíl obou barev světlo vyruší.
Výsledek se přiřadí k nejbližšímu skutečnému laku; sytou barvu dostane jen auto, které je sytější než odlesk oblohy na tmavé střeše.
"""
import numpy as np
import cv2

from auta5 import barva, vyrez
from spolecne import OUT

# laky lineárně (odrazivost); neutrální se vybírají podle jasu, barevné podle odstínu
SEDE = [(.082, (.018, .019, .022)), (.150, (.055, .057, .062)), (.24, (.125, .130, .135)), (.44, (.27, .28, .285)), (.60, (.43, .44, .445)), (9., (.74, .745, .74))]
ZEM = .25                                                  # takhle jasná (lineárně) je na snímku vozovka na slunci


def lin(c):
    c = np.asarray(c, float) / 255
    return np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    return np.round(np.where(c < .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055) * 255).astype(np.uint8)


def zeme(im, a, l, w):
    """Barva země kolem vozu ze čtyř stran; světlejší než .5 je sousední bílé auto nebo čára, na jedné straně leží stín samotného auta → nejjasnější ze zbylých."""
    n = im.shape[0]
    M = cv2.getRotationMatrix2D((n / 2, n / 2), np.degrees(a), 1.)
    r = cv2.warpAffine(im, M, (n, n))
    c, dx, dy = n / 2, l * 10, w * 10
    P = [r[int(c + s * (dy + 7) - 5):int(c + s * (dy + 7) + 5), int(c - dx * .8):int(c + dx * .8)] for s in (-1, 1)]
    P += [r[int(c - dy * .8):int(c + dy * .8), max(0, int(c + s * (dx + 9) - 6)):int(c + s * (dx + 9) + 6)] for s in (-1, 1)]
    P = [lin(np.median(p.reshape(-1, 3), 0)[::-1]) for p in P if p.size]
    P = [p for p in P if .008 < p.mean() < .5]
    return max(P, key=lambda c: c.sum()) if P else np.full(3, ZEM)


def lak(c, z):
    """c = barva auta, z = barva země vedle něj (lineárně) → lak."""
    m = z.mean()
    st = np.clip((.16 - m) / .08, 0, 1)                    # 0 = na slunci, 1 = celé ve stínu
    q = c * (1 + st * (ZEM / m * m / np.maximum(z, .004) - 1)) * .84
    m = float(q.max())
    s = (m - float(q.min())) / max(m, 1e-3)
    j = float(q @ (.3, .6, .1))
    r, g, b = q
    o = np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)) % 360
    s0 = .45 + .15 * st                                    # tmavá střecha odráží modrou oblohu, ve stínu nejvíc
    if s > (.62 if o < 262 else .5) and j > .012 or s > s0 and j > .035 or s > .24 and j > .2 and (o < 14 or 80 < o < 190):
        if o < 16 or o > 335:
            return (.36, .022, .020) if j > .055 else (.13, .012, .014)
        if o < 40:
            return (.52, .15, .025) if j > .15 and s > .72 else (.15, .085, .050) if j < .14 else (.42, .36, .27)
        if o < 72:
            return (.62, .42, .05) if s > .72 and j > .2 else (.40, .36, .28)
        if o < 190:
            return (.42, .58, .50) if j > .3 else (.10, .30, .07) if j > .12 else (.030, .075, .045)
        if o < 262:
            return (.16, .30, .46) if j > .24 else (.055, .15, .40) if j > .10 else (.022, .060, .20) if j > .04 else (.012, .024, .070)
        return (.11, .03, .06)
    return next(v for h, v in SEDE if j < h)


def main():
    A = np.fromfile(OUT + "auta0.bin", np.dtype([("x", "<i2"), ("n", "<i2"), ("a", "u1"), ("l", "u1"), ("w", "u1"), ("c", "u1", 3)]))
    x, z = A["x"] / 10., -A["n"] / 10.
    L = np.zeros((len(A), 3), np.uint8)
    por = np.lexsort((x, z // 60))
    for i in por:
        im = vyrez(x[i] - 4.4, z[i] - 4.4, 8.8)
        if not im.any():
            L[i] = srgb(SEDE[int(i) % 6][1])
            continue
        a, l, w = A["a"][i] / 255 * 2 * np.pi, A["l"][i] / 20., max(A["w"][i] / 20., 1.6)
        n = im.shape[0]
        L[i] = srgb(lak(lin(barva(im, n / 2, n / 2, -a, l, w)), zeme(im, -a, l, w)))
    np.save(OUT + "laky.npy", L)
    u, p = np.unique(L, axis=0, return_counts=True)
    for k in np.argsort(-p):
        print(u[k], f"{100 * p[k] / len(L):.1f} %")


if __name__ == "__main__":
    main()
