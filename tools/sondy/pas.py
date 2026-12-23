"""Narovnaný pás podél trati nebo ulice: snímek shora otočený tak, že osa vede vodorovně, a pod ním totéž s hranicemi ploch a nátěrem modelu.

Na jednom obrázku je vidět celá trať nebo ulice, takže vady vyniknou jako porušený vzor: chybějící oblouk troleje, zídka jinde, jiný povrch, záliv navíc.
python3 pas.py výstup.jpg trat|"název ulice" [od=0] [do=konec] [px na metr=5] [pološířka=9] [z|l]        z = jaro bez listí, l = léto
"""
import json
import sys

import cv2
import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d
from shapely import STRtree

from zaklad import WEB, vystup
from nahled import BARVA
from stavby_zaklad import Trat
from zelen_leto import orto10
from znaceni5 import orto5

DELKA = 1800                                             # bodů na řádek


class Osa:
    """Čára s krokem 1 m a normálou doprava; trať má osu uprostřed mezi kolejemi."""

    def __init__(self, jmeno):
        if jmeno == "trat":
            T = Trat()
            p = T.bod(T.s, T.eb / 2)[:, [0, 2]]
        else:
            J = json.load(open(WEB + "site.json", encoding="utf-8"))
            L = [shapely.LineString([(q[0], -q[1]) for q in e[7]]) for e in J["edges"] if J["names"][e[6]].replace("\xa0", " ") == jmeno and len(e[7]) > 1]
            if not L:
                sys.exit("ulice není v síti: " + jmeno)
            g = max(shapely.get_parts(shapely.line_merge(shapely.union_all(L, grid_size=.05))), key=lambda q: q.length)
            p = shapely.get_coordinates(shapely.line_interpolate_point(g, np.arange(0, g.length, 1.)))
            p = gaussian_filter1d(p, 2, axis=0, mode="nearest")
        self.p, self.s = p, np.arange(len(p), dtype=float)
        t = np.gradient(p, axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        self.n = np.c_[-t[:, 1], t[:, 0]]

    def bod(self, s):
        q = lambda a: np.c_[np.interp(s, self.s, a[:, 0]), np.interp(s, self.s, a[:, 1])]
        return q(self.p), q(self.n)


def snimek(O, s0, n, m, h, dr):
    """Pás snímku: n bodů podél osy, m bodů na metr, pološířka h metrů."""
    e = np.arange(-h, h, 1 / m)
    k = []
    for a in range(0, n, 12 * m):
        p, r = O.bod(s0 + np.arange(a, min(a + 12 * m, n)) / m)
        q = p[None] + r[None] * e[:, None, None]
        o = np.floor(q.reshape(-1, 2).min(0)) - 1
        w = int(np.ceil((q.reshape(-1, 2).max(0) - o).max()) + 2)
        jemny = dr == "z" and q[..., 0].max() < 1230     # snímek 5 cm sahá jen po kulisy
        f = 20 if jemny else 10
        im = orto5(o[0], o[1], w * f) if jemny else orto10(o[0], o[1], w * f, dr)
        if m < f:
            im = cv2.blur(im, (max(1, round(f / m)),) * 2)
        u = ((q - o) * f - .5).astype(np.float32)
        k.append(cv2.remap(im, u[..., 0], u[..., 1], cv2.INTER_LINEAR))
    return np.concatenate(k, 1)


def obrysy(O, im, s0, m, h, t, P, barva, plne=False):
    """Hranice (nebo výplň) polygonů modelu v souřadnicích pásu."""
    s = np.arange(s0 - 5, s0 + im.shape[1] / m + 5, 1.)
    s = s[(s >= 0) & (s <= O.s[-1])]
    p, r = O.bod(s)
    for i in t.query(shapely.LineString(p).buffer(h + 3), predicate="intersects"):
        for g in [P[i].exterior, *P[i].interiors]:
            c = shapely.get_coordinates(g if plne else shapely.segmentize(g, 2.))
            j = np.argmin(((c[:, None] - p[None]) ** 2).sum(-1), 1)
            d = c - p[j]
            e, u = (d * r[j]).sum(1), s[j] + d[:, 0] * r[j, 1] - d[:, 1] * r[j, 0]
            q = np.c_[(u - s0) * m, (e + h) * m]
            v = (np.abs(e) < h + 4) & (j > 0) & (j < len(s) - 1)
            if plne:
                if v.all() and np.ptp(q[:, 0]) < 60 * m:
                    cv2.fillPoly(im, [np.round(q * 8).astype(np.int32)], barva(i), cv2.LINE_AA, 3)
                continue
            for a, b, x, y in zip(q[:-1], q[1:], v[:-1], v[1:]):
                if x and y and np.abs(a - b).max() < 6 * m:
                    cv2.line(im, tuple(int(w) for w in np.round(a * 8)), tuple(int(w) for w in np.round(b * 8)), barva(i), 1, cv2.LINE_AA, 3)


def main():
    a = sys.argv[1:]
    O = Osa(a[1])
    s0, s1 = float(a[2]) if len(a) > 2 else 0., min(float(a[3]), O.s[-1]) if len(a) > 3 else O.s[-1]
    m, h, dr = int(a[4]) if len(a) > 4 else 5, float(a[5]) if len(a) > 5 else 9., a[6] if len(a) > 6 else "z"
    PL, ZN = vystup("plochy.pkl"), vystup("znaceni.pkl")
    P, Z = np.array([p for _, _, p in PL], object), np.array([q[1] for q in ZN], object)
    t, tz = STRtree(P), STRtree(Z)
    R = []
    for od in np.arange(s0, s1, DELKA / m):
        n = min(DELKA, int((s1 - od) * m))
        if n < 20:
            continue
        im = np.ascontiguousarray(snimek(O, od, n, m, h, dr))
        ob = im.copy()
        obrysy(O, ob, od, m, h, tz, Z, lambda i: (90, 255, 90), True)
        ob = cv2.addWeighted(im, .45, ob, .55, 0)
        obrysy(O, ob, od, m, h, t, P, lambda i: BARVA.get(PL[i][0], (0, 0, 0)))
        for q in range(0, n, 10 * m):
            cv2.line(im, (q, 0), (q, 9 if q % (50 * m) == 0 else 4), (0, 255, 255), 1)
        cv2.putText(im, "%d" % od, (3, 20), 0, .42, (0, 255, 255), 1, cv2.LINE_AA)
        R.append(np.pad(np.vstack([im, ob, np.zeros((5, n, 3), np.uint8)]), ((0, 0), (0, DELKA - n), (0, 0))))
    cv2.imwrite(a[0], np.vstack(R), [1, 88])
    print(a[1], "délka %.0f m" % O.s[-1], "řádků", len(R), np.vstack(R).shape)


if __name__ == "__main__":
    sys.exit(main())
