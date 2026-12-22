"""Společné: 3D budovy IPR v souřadnicích scény, půdorysy střech."""
import numpy as np
import shapely

from spolecne import O, nacti


def nacti_b():
    B, A = nacti("bud3d.pkl")
    B = {k: np.stack([v[..., 0] - O[0], v[..., 2] - 300, O[1] - v[..., 1]], -1) for k, v in B.items()}   # x, y (výška), z
    return B, A


def nahore(T, mez=.2):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    l = np.linalg.norm(n, axis=1)
    return np.abs(n[:, 1]) / np.maximum(l, 1e-9) > mez, n, l


def pudorys(T):
    m, n, l = nahore(T)
    P = [shapely.Polygon(x[:, [0, 2]]) for x in T[m]]
    P = [p.buffer(0) for p in P if p.area > 1e-4]
    return shapely.union_all(np.array(P, object), grid_size=.01) if P else shapely.Polygon()
