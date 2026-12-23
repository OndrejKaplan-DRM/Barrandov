"""Narovnaný pás podél trati nebo libovolné čáry: snímek shora otočený tak, že osa vede vodorovně, a přes něj hranice ploch modelu.

Na jednom obrázku je vidět celá trať, takže vady vyniknou jako odchylka od pravidelného vzoru: chybějící oblouk troleje, zídka jinde, jiný povrch, posunuté nástupiště.
python3 pas.py výstup.jpg od do [px na metr=5] [pološířka=9] [z|l]        staničení koleje A v metrech; z = jaro bez listí, l = léto
"""
import sys

import cv2
import numpy as np
import shapely
from shapely import STRtree

from zaklad import vystup
from nahled import BARVA
from stavby_zaklad import Trat
from zelen_leto import orto10

DELKA = 1800                                             # bodů na řádek


def osa(T, s):
    """Bod uprostřed mezi kolejemi a normála doprava pro staničení s."""
    p = T.bod(s, np.interp(s, T.s, T.eb) / 2)[:, [0, 2]]
    return p, np.c_[np.interp(s, T.s, T.n[:, 0]), np.interp(s, T.s, T.n[:, 1])]


def snimek(T, s0, n, m, h, dr):
    """Pás snímku: n bodů podél osy, m bodů na metr, pološířka h metrů."""
    e = np.arange(-h, h, 1 / m)
    k = []
    for a in range(0, n, 12 * m):
        s = s0 + np.arange(a, min(a + 12 * m, n)) / m
        p, r = osa(T, s)
        q = p[None] + r[None] * e[:, None, None]
        o = np.floor(q.reshape(-1, 2).min(0)) - 1
        im = orto10(o[0], o[1], int(np.ceil((q.reshape(-1, 2).max(0) - o).max()) + 2) * 10, dr)
        if m < 10:
            im = cv2.blur(im, (int(10 / m), int(10 / m)))
        u = ((q - o) * 10 - .5).astype(np.float32)
        k.append(cv2.remap(im, u[..., 0], u[..., 1], cv2.INTER_LINEAR))
    return np.concatenate(k, 1)


def obrysy(T, im, s0, m, h, t, P, K):
    """Hranice ploch modelu v souřadnicích pásu."""
    s = np.arange(s0 - 5, s0 + im.shape[1] / m + 5, 1.)
    p, r = osa(T, s)
    for i in t.query(shapely.LineString(p).buffer(h + 3)):
        for g in [P[i].exterior, *P[i].interiors]:
            c = shapely.get_coordinates(shapely.segmentize(g, 2.))
            j = np.argmin(((c[:, None] - p[None]) ** 2).sum(-1), 1)
            d = c - p[j]
            tx = np.c_[r[j, 1], -r[j, 0]]
            e, u = (d * r[j]).sum(1), s[j] + (d * tx).sum(1)
            q = np.c_[(u - s0) * m, (e + h) * m]
            v = (np.abs(e) < h + 4) & (j > 0) & (j < len(s) - 1)
            for a, b, x, y in zip(q[:-1], q[1:], v[:-1], v[1:]):
                if x and y and np.abs(a - b).max() < 6 * m:
                    cv2.line(im, tuple(int(w) for w in np.round(a * 8)), tuple(int(w) for w in np.round(b * 8)), BARVA.get(K[i], (0, 0, 0)), 1, cv2.LINE_AA, 3)


def main():
    a = sys.argv[1:]
    s0, s1 = float(a[1]), float(a[2])
    m, h, dr = int(a[3]) if len(a) > 3 else 5, float(a[4]) if len(a) > 4 else 9., a[5] if len(a) > 5 else "z"
    T = Trat()
    PL = vystup("plochy.pkl")
    P = np.array([p for _, _, p in PL], object)
    K = [k for k, _, _ in PL]
    t = STRtree(P)
    R = []
    for od in np.arange(s0, s1, DELKA / m):
        n = min(DELKA, int((s1 - od) * m))
        im = np.ascontiguousarray(snimek(T, od, n, m, h, dr))
        ob = im.copy()
        obrysy(T, ob, od, m, h, t, P, K)
        for q in range(0, n, 10 * m):
            cv2.line(im, (q, 0), (q, 9 if q % (50 * m) == 0 else 4), (0, 255, 255), 1)
        cv2.putText(im, "%d" % od, (3, 20), 0, .42, (0, 255, 255), 1, cv2.LINE_AA)
        v = np.vstack([im, ob, np.zeros((5, n, 3), np.uint8)])
        R.append(np.pad(v, ((0, 0), (0, DELKA - n), (0, 0))))
    cv2.imwrite(a[0], np.vstack(R), [1, 88])
    print("řádků", len(R), np.vstack(R).shape)


if __name__ == "__main__":
    sys.exit(main())
