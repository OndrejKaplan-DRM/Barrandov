"""Protihluková stěna z tmavě mořených půlkulatých kůlů mezi ocelovými sloupky, podle snímku z kabiny tramvaje u Geologické (Panoramax, 9. 10. 2025).

Pole asi po 3,8 m, v polovině výšky vodorovná spára, koruna jde po polích ve stupních, sloupky ji o kus převyšují. Zblízka mají kůly skutečný tvar, zdálky je stěna hladká."""
import numpy as np
import shapely
from shapely.geometry import LineString

from stavby_zaklad import G, prekazka, zblizka, zem

DREVO, SPARA, OCEL = (50, 42, 37), (24, 21, 19), (146, 150, 152)
KUL = .105


def stena(P, h, tl=.12):
    l = LineString(P)
    n = max(1, int(round(l.length / 3.8)))
    R = shapely.get_coordinates(shapely.line_interpolate_point(l, np.linspace(0, l.length, n + 1)))
    y = zem(R[:, 0], R[:, 1])
    pole = []
    for a, b, ya, yb in zip(R[:-1], R[1:], y[:-1], y[1:]):
        L = float(np.hypot(*(b - a)))
        if L < .4:
            continue
        d, top, dole = (b - a) / L, round((ya + yb) / 2 * 5) / 5 + h, min(ya, yb) - .35
        m, nv = (a + b) / 2, np.array([-d[1], d[0]])
        G.b(DREVO, "drevo").kvadr([m[0], dole, m[1]], d, L, top - dole, tl)
        prekazka(np.array([a, b]), np.full(2, dole), np.full(2, top))
        stred = top - h * .5
        with zblizka():
            k = int(L / KUL)
            u = (np.arange(k) + .5) * L / k
            for st in (-1, 1):                           # půlkulatý profil: tři plošky na kůl
                prof = [(-.5, 0.), (-.28, .038), (.28, .038), (.5, 0.)]
                for z0, z1 in ((dole, stred - .012), (stred + .012, top)):
                    for (p, v), (q, w) in zip(prof[:-1], prof[1:]):
                        A = a + d * (u + p * KUL)[:, None] + nv * st * (tl / 2 + .002 + v)
                        B = a + d * (u + q * KUL)[:, None] + nv * st * (tl / 2 + .002 + w)
                        A, B = (B, A) if st < 0 else (A, B)
                        f = lambda c, v_: np.c_[c[:, 0], np.full(len(c), v_), c[:, 1]]
                        G.b(DREVO, "drevo").ctyrky(f(A, z0), f(B, z0), f(B, z1), f(A, z1))
            G.b(SPARA, "hladka").kvadr([m[0], stred - .014, m[1]], d, L, .028, tl + .01)
        pole.append((top, dole))
    for i, q in enumerate(R):
        s = pole[max(0, i - 1):i + 1]
        if s:
            top, dole = max(v[0] for v in s), min(v[1] for v in s)
            d = R[min(i + 1, n)] - R[max(i - 1, 0)]
            G.b(OCEL, "kov").kvadr([q[0], dole, q[1]], d / max(np.hypot(*d), 1e-9), .15, top - dole + .12, .24)
