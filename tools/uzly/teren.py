"""Výškové pole bez propadů kolem zapuštěných ramp (metrový výškopis je u zdí rozmazaný) a pomocné rastry uzlů.

vyska1.npy (z koleje.py) → vyska.npy. Dno ramp, schodiště a podesty nejsou v poli, dávají je přesné záplaty v tin.py.
"""
import os
import pickle
import sys

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from shapely import STRtree

import uzke  # noqa: E402
from zdroje import OUT, UZLY, X0, Z0, vystup  # noqa: I001 (zdroje přidá cestu ke gen2)
from spolecne import T  # noqa: E402


def reseni():
    with open(UZLY + "reseni.pkl", "rb") as f:
        return pickle.load(f)


def uzke_pruhy():
    """Záplaty z uzke.py (tělesa zdí, chodníky mezi zdmi, plochy u schodů); prázdné, dokud neběžel."""
    return vystup("uzly/uzke.pkl") if os.path.exists(UZLY + "uzke.pkl") else []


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
    if z["druh"] == "body":
        return uzke.vzorky(z, x, zz)
    u = (np.asarray(x) - z["o"][0]) * z["e"][0] + (np.asarray(zz) - z["o"][1]) * z["e"][1]
    y = np.interp(u, z["u"], z["y"])
    if z["druh"] == "navaz":
        t = np.clip(u / z["u"][-1], 0, 1)
        t = t * t * (3 - 2 * t)
        y = y * (1 - t) + H(x, zz) * t
    return y


def _svah(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def napoj(H, R, mez=1.1):
    """Terén plynule doběhne ke koncům schodišť, k podestám a k nástupištím. Metrový výškopis je u schodů rozmazaný (rozdíl v polovině míst přes 30 cm)
    a bez opravy zůstane vedle posledního stupně zlom. Přes opěrnou zeď ani dům se oprava nepřenáší."""
    def h(x, z):
        a, b = np.clip(x - X0 - .5, 0, H.shape[1] - 1.001), np.clip(z - Z0 - .5, 0, H.shape[0] - 1.001)
        i, j = a.astype(int), b.astype(int)
        f, g = a - i, b - j
        return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g
    podesty = np.array([g for g, _ in R["podesty"]], object)
    ramena = np.array([r["obrys"] for r in R["ramena"]], object)
    tp, tr = STRtree(podesty), STRtree(ramena)
    C = []                                               # (tvar, výška): úsečka na konci ramene nebo obvod podesty
    for k, r in enumerate(R["ramena"]):
        for p, sm, y in ((r["a"], -1, r["y0"]), (r["b"], 1, r["y1"])):
            q = np.asarray(p, float) + np.asarray(r["d"]) * sm * .1
            b = shapely.Point(q)
            if len(tp.query(b, predicate="dwithin", distance=.35)) or any(i != k for i in tr.query(b, predicate="dwithin", distance=.3)):
                continue                                 # pokračuje podestou nebo dalším ramenem
            e = np.asarray(r["e"]) * (r["w"] / 2 - .1)
            C.append((shapely.LineString([q - e, q + e]), y))
    C += [(shapely.Polygon(g.exterior), y) for g, y in R["podesty"] if g.geom_type == "Polygon"]
    # nástupiště má výšku od kolejí: chodník a trávník za ním k ní doběhnou, nezůstane tam schod
    C += [(shapely.Polygon(p.exterior), lambda q, z=z: vyska_zaplaty(z, q[:, 0], q[:, 1], h)) for z in R["zaplaty"] if z.get("id") in ("nástupiště", "u lávky", "pod mostem")
          for p in shapely.get_parts(z["g"]) if p.geom_type == "Polygon"]
    prek = np.array([l for k, l in vystup("zdi.pkl")] + [p.exterior for d, _, p in vystup("plochy.pkl") if d == "dum"], object)
    tz = STRtree(prek)
    voz = np.isin(np.load(OUT + "trida.npy", mmap_mode="r"), [T["vozovka"] + 1, T["parkoviste"] + 1])   # vozovka zůstane hladká
    W, D = np.zeros(H.shape, np.float32), np.zeros(H.shape, np.float32)
    n = 0
    for g, y in C:
        J, I = body(g.buffer(5.5))
        if not len(J):
            continue
        P = shapely.points(I + X0 + .5, J + Z0 + .5)
        S = shapely.shortest_line(P, g)
        q = shapely.get_coordinates(S).reshape(-1, 2, 2)[:, 1]
        d = shapely.length(S)
        dl = (y(q) if callable(y) else y) - h(q[:, 0], q[:, 1])
        w = _svah(1 - d / (1.8 + 1.7 * np.abs(dl))) * (np.abs(dl) < mez) * np.where(voz[J * 2 + 1, I * 2 + 1], .25, 1.)
        m = w > .01
        if not m.any():
            continue
        i, _ = tz.query(S[m], predicate="crosses")       # za zdí nebo domem jiná úroveň
        k = np.flatnonzero(m)
        w[k[np.unique(i)]] = 0
        np.add.at(W, (J, I), w)
        np.add.at(D, (J, I), w * dl)
        n += 1
    H += D / np.maximum(W, 1)
    return n, float(np.abs(D / np.maximum(W, 1)).max())


def main():
    H = np.load(OUT + "vyska1.npy").astype(np.float64)
    n = 0
    R = reseni()
    for g, konec in R["vypln"]:
        n += vypln(H, g.difference(konec))
    for q in R.get("strechy", ()):                       # parkoviště na střeše garáže, do dálky; zblízka přesná záplata
        J, I = body(q["g"].buffer(-.9))
        H[J, I] = q["y"]
    print("terén napojen na konce schodišť a podesty: %d míst, nejvíc o %.2f m" % napoj(H, R))
    if os.path.exists(OUT + "potoky.pkl"):
        import potoky
        print("koryta potoků zapuštěna v %d bodech" % potoky.zahloub(H))
    import namesti
    namesti.teren(H)
    np.save(OUT + "vyska.npy", H.astype(np.float32))
    print("zasypáno bodů", n)


if __name__ == "__main__":
    sys.exit(main())
