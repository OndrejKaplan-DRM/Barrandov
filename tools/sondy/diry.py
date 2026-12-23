"""Doplněk sondy dron: díry ve stěnách. Obejde domy ve výšce, najde místa, kde je zvenku vidět rub stěny, a seskupí je po domech.

python3 diry.py [kolik nejhorších ukázat] – měření dělá test/diry.mjs (~5 min), pohledy na nejhorší místa zapíše do v2/sondy/diry_pohledy.json
(`node test/v.mjs vysoka d0,d1,… <soubor>`)."""
import json
import os
import subprocess
import sys

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from zaklad import OUT, Svet, vystup

KDE = (-1500, -900, 1240, 760)                           # sídliště a okolí, kde se dá dojít [x0, z0, x1, z1]
KROK, VYSKA, MEZ = 170., 34., 100                        # rozteč stanovišť a výška letu [m]; skupina od tolika bodů obrazu je díra, menší je spára
VEN = OUT + "sondy/"


def mista():
    """Stanoviště v pravidelné síti posunutá mimo domy."""
    D = shapely.union_all(np.array([p for d, _, p in vystup("plochy.pkl") if d == "dum"], object)).buffer(4)
    shapely.prepare(D)
    x0, z0, x1, z1 = KDE
    L = []
    for x in np.arange(x0, x1, KROK):
        for z in np.arange(z0, z1, KROK):
            for dx, dz in ((0, 0), (12, 0), (0, 12), (-12, 0), (0, -12), (20, 20), (-20, -20)):
                if not shapely.contains_xy(D, x + dx, z + dz):
                    L.append([float(x + dx), float(z + dz), VYSKA])
                    break
    return L


def skupiny(S):
    """Sousední místa (do 6 m) patří k jedné díře: [bodů, střed, pohled s nejvíc body, rozměr]."""
    P = np.array([[float(v) for v in k.split(",")] for k in S])
    V = list(S.values())
    if not len(P):
        return []
    C = np.array([v[0] for v in V], float)
    E = cKDTree(P).query_pairs(6., output_type="ndarray")
    n, l = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (len(P), len(P))), False)
    G = []
    for c in range(n):
        i = np.flatnonzero(l == c)
        b = {}
        for j in i:
            b[tuple(V[j][3:7])] = b.get(tuple(V[j][3:7]), 0) + V[j][2]
        G.append((int(C[i].sum()), np.average(P[i], axis=0, weights=C[i]), max(b, key=b.get), np.ptp(P[i], axis=0)))
    return sorted(G, key=lambda g: -g[0])


def main():
    kolik = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    os.makedirs(VEN, exist_ok=True)
    M = mista()
    json.dump(M, open(VEN + "diry_mista.json", "w"))
    zk = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "test", "diry.mjs")
    subprocess.run(["node", zk, VEN + "diry_mista.json", VEN + "diry.json"], check=True)
    S = json.load(open(VEN + "diry.json"))
    G = skupiny(S)
    T = Svet()
    print("stanovišť %d, bodů rubu %d, skupin %d, děr nad %d bodů: %d" % (len(M), sum(v[0] for v in S.values()), len(G), MEZ, sum(g[0] > MEZ for g in G)))
    J = {}
    for i, (n, p, (x, z, h, _), r) in enumerate(G[:kolik]):
        uh = 2 * np.degrees(np.arctan(max(9, .9 * np.hypot(r[0], r[2])) / max(np.hypot(x - p[0], z - p[2]), 1)))
        J["d%d" % i] = dict(eye=[x, z, h], look=[float(p[0]), float(p[1] - T.vyska(p[0], p[2])), float(p[2])], fov=float(np.clip(uh, 9, 60)), time=[2026, 5, 18, 12.5], w="jasno")
        print("  d%d: %d bodů, (%.0f, %.0f), výška %.1f m n. O, rozměr %.0f × %.0f m" % (i, n, p[0], p[2], p[1], r[0], r[2]))
    json.dump(J, open(VEN + "diry_pohledy.json", "w"))


if __name__ == "__main__":
    main()
