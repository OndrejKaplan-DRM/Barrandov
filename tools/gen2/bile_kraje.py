"""Bílá čára u kraje vozovky pokračuje i tam, kde ji mapa zakryla trávou: čára leží vždycky na asfaltu → kraje.pkl [Polygon].

Technická mapa má místy kraj vozovky o metr vedle a hrana dělá esíčko, které ve skutečnosti není. Konec každé plné čáry se proto sleduje po snímku 5 cm
dál (nátěr je o 50–90 stupňů jasu světlejší než okolí, obrubník jen o 30) a asfalt se doplní do 0,42 m za její osu. Čte cary.pkl z minulého běhu.
"""
import sys

import cv2
import numpy as np
import shapely
from shapely.geometry import LineString

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

import znaceni5 as Z5  # noqa: E402
from spolecne import uloz, vystup  # noqa: E402

NATER, ZTRATA, DOSAH = 45, 14, 140                           # rozdíl jasu, m bez čáry, m nejdál
T = np.arange(-1., 3., .1)
O_ = np.arange(-.7, .71, .05)


def stopuj(p0, p1, muze):
    """Body čáry po metru od p1 ve směru p0 → p1 a jejich zřetelnost; muze(bod) = kudy čára smí vést."""
    p, u = np.array(p1, float), np.subtract(p1, p0)
    u /= np.hypot(*u)
    B, Q, bez = [p.copy()], [99.], 0
    for _ in range(DOSAH):
        c, n = p + u, np.array([-u[1], u[0]])
        if not muze(c):
            break
        r = c - 6
        g = cv2.cvtColor(Z5.orto5(r[0], r[1], 240), cv2.COLOR_BGR2GRAY).astype(np.float32)
        X = c + u * T[None, :, None] + n * O_[:, None, None]
        f = np.median(cv2.remap(g, ((X[..., 0] - r[0]) * 20 - .5).astype(np.float32), ((X[..., 1] - r[1]) * 20 - .5).astype(np.float32), cv2.INTER_LINEAR), 1)
        f = np.convolve(f, np.ones(5) / 5, "same")
        e = np.array([f[i] - .5 * (f[i - 8] + f[i + 8]) for i in range(8, len(f) - 8)]) - np.abs(O_[8:-8]) * 4
        i = int(np.argmax(e))
        if e[i] > NATER:
            c = c + n * np.clip(O_[i + 8], -.12, .12) * .6
            u = .96 * u + .04 * (c - p) / np.hypot(*(c - p))
            u /= np.hypot(*u)
            bez = 0
        else:
            bez += 1
            if bez > ZTRATA:
                break
        p = c
        B.append(p.copy())
        Q.append(e[i])
    return np.array(B[:len(B) - bez]), np.array(Q[:len(Q) - bez])


def silnice():
    """Okolí ulic, které mívají vodicí čáru; jinde (parkoviště, dvory) je světlý pruh spíš atika nebo obrubník."""
    N, W, _ = geo.osm()
    o = []
    for i, (n, t) in W.items():
        if len(n) > 1 and t.get("highway", "").split("_")[0] in ("trunk", "primary", "secondary", "tertiary"):
            p = geo.pts(N, W[i])
            o.append(LineString(np.c_[p[:, 0], -p[:, 1]]).buffer(8.5, cap_style="flat"))
    return shapely.union_all(o)


def main():
    S = vystup("plochy0.pkl")                                 # pohled shora před opravou, aby byl výsledek pokaždé stejný
    R = shapely.union_all([q for d, k, q in S if d in ("vozovka", "parkoviste") and k not in (797, 798, 799)], grid_size=.01)
    blizko = shapely.intersection(R.buffer(1.6), silnice())
    shapely.prepare(blizko)
    o, km = [], 0.
    for c in vystup("cary.pkl"):
        q = np.asarray(c[0])
        if c[3] != "P" or c[2] != "bila" or q[:, 0].max() > 1225 or np.hypot(*np.diff(q, axis=0).T).sum() < 4:
            continue
        for k in (q, q[::-1]):
            l = LineString(k)
            a = shapely.get_coordinates(l.interpolate(max(0, l.length - 5)))[0]
            B, Q = stopuj(a, k[-1], lambda b: shapely.contains_xy(blizko, *b))
            if len(B) > 5 and np.median(Q) > NATER + 5:
                o.append(LineString(B))
                km += len(B) / 1e3
    trava = shapely.union_all([q for d, _, q in S if d in ("trava", "pole")], grid_size=.005)      # jen na úkor trávníku, ne zdí a chodníků
    X = shapely.intersection(shapely.union_all([g.buffer(.42, cap_style="flat") for g in o]), trava, grid_size=.005)
    # jen souvislé kusy, které stojí za opravu: aspoň 6 cm do trávy v délce několika metrů
    K = [g for g in shapely.get_parts(X.buffer(-.03).buffer(.03)) if g.geom_type == "Polygon" and g.area > .6]
    uloz("kraje.pkl", K)
    print("sledovaných čar", len(o), "%.1f km" % km, "oprav kraje", len(K), "%.0f m2" % sum(g.area for g in K))
    for g in sorted(K, key=lambda g: -g.area)[:25]:
        c = g.representative_point()
        print("   [%d, %d] %.1f m2, šířka %.2f m" % (c.x, c.y, g.area, 2 * g.area / g.length))


if __name__ == "__main__":
    sys.exit(main())
