"""Sonda 4 · dron: jestli domy, střechy a balkony odpovídají skutečnosti. Zatím první část: domy, které v modelu chybějí.

python3 dron.py [jen kontrola, …]"""
import sys

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import Polygon

from zaklad import HRANICE, X0, Z0, Z1, Svet, Zprava, vystup

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

S = Svet()
Z = Zprava("dron")
POD_ZEMI = ("roof", "carport", "no", "garages")          # přístřešky a podzemní garáže nejsou domy


def chybi():
    """Domy z mapy (OSM, prosinec 2026) nad 38 m², pod kterými není v modelu střecha ani stavba."""
    N, W, _ = geo.osm()
    G = np.array([q[0] for q in vystup("budovy.pkl")["strechy"]] + [p for k, _, p in S.plochy if k in ("dum", "stavba")], object)
    G = shapely.make_valid(G)
    t = STRtree(G)
    n = plocha = 0
    for i, (u, tg) in W.items():
        if not tg.get("building") or tg["building"] in POD_ZEMI or u[0] != u[-1] or len(u) < 4:
            continue
        p = geo.pts(N, W[i])
        g = Polygon(np.c_[p[:, 0], -p[:, 1]]).buffer(0)
        if g.is_empty or g.area < 38:
            continue
        c = g.centroid
        if not (X0 + 4 < c.x < HRANICE and Z0 + 4 < c.y < Z1 - 4):
            continue
        n += 1
        j = t.query(g, predicate="intersects")
        if len(j) and shapely.union_all(shapely.intersection(G[j], g)).area > .3 * g.area:
            continue
        plocha += g.area
        Z.nalez("dům z mapy v modelu chybí", c.x, c.y, g.area, "%s %s, %.0f m2" % (tg["building"], tg.get("name", ""), g.area))
    Z.mira("domů z mapy v oblasti", n)
    Z.mira("chybějící zastavěná plocha", plocha, " m2", "0")


def main():
    vse = dict(chybi=chybi)
    for k in sys.argv[1:] or vse:
        vse[k]()
    Z.uloz(8)


if __name__ == "__main__":
    main()
