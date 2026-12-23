"""Přesná výška hotové sítě povrchu (tin.py) v libovolném bodě; metrový rastr výšek je na kolejnice a prahy hrubý."""
import os

import numpy as np
import shapely

from spolecne import BUNKA, OUT


class PovrchTin:
    def __init__(self):
        self.b = {}

    def _bunka(self, k):
        if k not in self.b:
            f = OUT + "tin/%d_%d.npz" % k
            self.b[k] = None
            if os.path.exists(f):
                d = np.load(f)
                t = d["v0"][d["i0"].astype(int)][:, :, :3] / [500., 200., 500.] + [k[0] * BUNKA, 0, k[1] * BUNKA]
                self.b[k] = t, shapely.STRtree(shapely.polygons(t[:, :, [0, 2]]))
        return self.b[k]

    def vyska(self, x, z):
        """Výšky v bodech (x, z); kde povrch není, NaN."""
        x, z = np.asarray(x, float), np.asarray(z, float)
        o = np.full(len(x), np.nan)
        I, J = np.floor(x / BUNKA).astype(int), np.floor(z / BUNKA).astype(int)
        for k in set(zip(I.tolist(), J.tolist())):
            b = self._bunka(k)
            if b is None:
                continue
            m = np.flatnonzero((I == k[0]) & (J == k[1]))
            i, j = b[1].query(shapely.points(x[m], z[m]), predicate="intersects")
            a = b[0][j]
            p, q, r = a[:, 0], a[:, 1], a[:, 2]
            d = (q[:, 0] - p[:, 0]) * (r[:, 2] - p[:, 2]) - (r[:, 0] - p[:, 0]) * (q[:, 2] - p[:, 2])
            ok = np.abs(d) > 1e-9
            i, p, q, r, d = i[ok], p[ok], q[ok], r[ok], d[ok]
            u = ((x[m[i]] - p[:, 0]) * (r[:, 2] - p[:, 2]) - (r[:, 0] - p[:, 0]) * (z[m[i]] - p[:, 2])) / d
            v = ((q[:, 0] - p[:, 0]) * (z[m[i]] - p[:, 2]) - (x[m[i]] - p[:, 0]) * (q[:, 2] - p[:, 2])) / d
            o[m[i]] = p[:, 1] + u * (q[:, 1] - p[:, 1]) + v * (r[:, 1] - p[:, 1])
        return o
