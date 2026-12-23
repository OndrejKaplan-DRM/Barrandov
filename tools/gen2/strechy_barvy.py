"""Barvy strmých střech na vysokých domech (jehlany věží, pultové nástavby) z fotogrammetrie při pohledu přesně shora.

Letecký snímek vysoké střechy leží kvůli náklonu o metry vedle půdorysu, takže jehlan na čtyřicetimetrové věži dostával barvu ploché střechy vedle.
Výstup strechy_barvy.pkl: {(dům, x, z středu kusu na metry): lineární barva}. Pustit po změně modelu domů, před budovy.py.
"""
import sys

import numpy as np
import shapely

from spolecne import O, OUT, X0, X1, Z0, Z1, uloz

sys.path.insert(0, "/home/claude/barrandov/gen")
import meshview as mv  # noqa: E402

VYSKA = 12.                                              # nižší domy mají náklon snímku pod metr


def klic(k, t):
    """Klíč kusu střechy: číslo domu a střed jeho vrcholů na metry."""
    return k, int(round(t[..., 0].mean())), int(round(t[..., 2].mean()))


def strme(t):
    """Kusy strmé střechy: [(obrys, trojúhelníky)] ze souřadnic scény (n × 3 × 3)."""
    from strechy import kusy_strech
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    s = np.abs(n[:, 1]) / np.maximum(np.linalg.norm(n, axis=1), 1e-9)
    t = t[(s > .12) & (s <= .985)]
    if not len(t):
        return []
    g = kusy_strech(t)
    out = []
    for h in np.unique(g):
        U = shapely.union_all(np.array([shapely.Polygon(x[:, [0, 2]]).buffer(0) for x in t[g == h]], object), grid_size=.005)
        out.append((U, t[g == h]))
    return out


def barva(U, res=.2):
    x0, z0, x1, z1 = U.bounds
    a, b, c, d = O[0] + x0, O[1] - z1, O[0] + x1, O[1] - z0
    ids = mv.leaves((a - 2, b - 2, c + 2, d + 2))
    mv.fetch(ids)
    w, h = int((c - a) / res) + 1, int((d - b) / res) + 1
    r = mv.view(ids, np.array([a, d, 300.]), (1, 0, 0), (0, -1, 0), (0, 0, 1), w, h, res, -200, 300)
    im = r[0] if isinstance(r, tuple) else r
    x, z = np.meshgrid(x0 + (np.arange(im.shape[1]) + .5) * res, z0 + (np.arange(im.shape[0]) + .5) * res)
    m = shapely.contains_xy(U.buffer(-.3), x, z) & (im.max(-1) > 0)
    if m.sum() < 12:
        return None
    v = im[m].astype(np.float32)[:, ::-1] / 255
    v = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
    j = v.mean(1)
    return np.median(v[j > np.percentile(j, 40)], 0) * .8


def main():
    from budovy0 import nacti_vse
    B, _ = nacti_vse()
    H = np.load(OUT + "vyska.npy", mmap_mode="r")
    V = {}
    for k, q in B.items():
        t = np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1)
        c = t.reshape(-1, 3)
        if c[:, 0].min() < X0 + 2 or c[:, 0].max() > X1 - 2 or c[:, 2].min() < Z0 + 2 or c[:, 2].max() > Z1 - 2:
            continue
        for U, s in strme(t):
            if U.area > 4 and s[..., 1].min() - float(H[int(U.centroid.y - Z0), int(U.centroid.x - X0)]) > VYSKA:
                v = barva(U)
                if v is not None:
                    V[klic(k, s)] = v
    uloz("strechy_barvy.pkl", V)
    print("strmých střech na vysokých domech", len(V))


if __name__ == "__main__":
    sys.exit(main())
