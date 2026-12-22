"""Výškové pole bez propadů kolem zapuštěných ramp (metrový výškopis je u zdí rozmazaný) a pomocné rastry uzlů.

vyska1.npy (z koleje.py) → vyska.npy. Dno ramp, schodiště a podesty nejsou v poli, dávají je přesné záplaty v tin.py.
"""
import pickle
import sys

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

from zdroje import OUT, UZLY, X0, Z0


def reseni():
    with open(UZLY + "reseni.pkl", "rb") as f:
        return pickle.load(f)


def body(g):
    """Středy metrových políček uvnitř tvaru: řádky, sloupce."""
    x0, z0, x1, z1 = g.bounds
    i, j = np.arange(int(np.floor(x0 - X0)), int(np.ceil(x1 - X0)) + 1), np.arange(int(np.floor(z0 - Z0)), int(np.ceil(z1 - Z0)) + 1)
    I, J = (a.ravel() for a in np.meshgrid(i, j))
    m = shapely.contains_xy(g, I + X0 + .5, J + Z0 + .5)
    return J[m], I[m]


def vypln(H, g):
    """Uvnitř g nahradí výšky hladkou blánou napnutou přes okraj (Laplaceova rovnice)."""
    J, I = body(g)
    m = (I > 0) & (J > 0) & (I < H.shape[1] - 1) & (J < H.shape[0] - 1)
    J, I = J[m], I[m]
    if not len(I):
        return 0
    c = {(a, b): k for k, (a, b) in enumerate(zip(J, I))}
    r, s, v, b = [], [], [], np.zeros(len(I))
    for k, (a, q) in enumerate(zip(J, I)):
        r.append(k), s.append(k), v.append(4.)
        for da, dq in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = c.get((a + da, q + dq))
            if n is None:
                b[k] += H[a + da, q + dq]
            else:
                r.append(k), s.append(n), v.append(-1.)
    H[J, I] = spsolve(coo_matrix((v, (r, s)), shape=(len(I), len(I))).tocsr(), b)
    return len(I)


def vyska_zaplaty(z, x, zz, H=None):
    """Výška záplaty v bodech; H = funkce základního pole pro plynulé napojení."""
    u = (np.asarray(x) - z["o"][0]) * z["e"][0] + (np.asarray(zz) - z["o"][1]) * z["e"][1]
    y = np.interp(u, z["u"], z["y"])
    if z["druh"] == "navaz":
        t = np.clip(u / z["u"][-1], 0, 1)
        t = t * t * (3 - 2 * t)
        y = y * (1 - t) + H(x, zz) * t
    return y


def main():
    H = np.load(OUT + "vyska1.npy").astype(np.float64)
    n = 0
    R = reseni()
    for g, konec in R["vypln"]:
        n += vypln(H, g.difference(konec))
    for q in R.get("strechy", ()):                       # parkoviště na střeše garáže, do dálky; zblízka přesná záplata
        J, I = body(q["g"].buffer(-.9))
        H[J, I] = q["y"]
    np.save(OUT + "vyska.npy", H.astype(np.float32))
    print("zasypáno bodů", n)


if __name__ == "__main__":
    sys.exit(main())
