"""Kolik oblohy vidí zem pod mosty, v podloubí, průchodech a v zářezech ramp (násobí mapu obloha.webp, síť 2 m).

Podíl oblohy vážený kosinem: vodorovná deska ve výšce h zakrývá ve vzdálenosti r1–r2 od místa h²/(h²+r1²) − h²/(h²+r2²),
svislá stěna výšky v ve vzdálenosti r zakrývá v²/(v²+r²). Průměr přes 24 azimutů.
"""
import pickle

import numpy as np
import shapely

import podchody
from zdroje import OUT, UZLY, X0, Z0

AZ = [np.array([np.cos(a), np.sin(a)]) for a in (np.arange(24) + .5) * np.pi / 12]
K = 2.


def policka(g, w, h, okraj=0.):
    """Středy polí sítě v dosahu tvaru: řádky, sloupce, body."""
    x0, z0, x1, z1 = g.bounds
    i = np.arange(max(0, int((x0 - okraj - X0) / K)), min(w - 1, int((x1 + okraj - X0) / K)) + 1)
    j = np.arange(max(0, int((z0 - okraj - Z0) / K)), min(h - 1, int((z1 + okraj - Z0) / K)) + 1)
    I, J = (a.ravel() for a in np.meshgrid(i, j))
    return J, I, np.c_[I * K + K / 2 + X0, J * K + K / 2 + Z0]


def pod_deskou(P, v, g, dosah=45.):
    """Podíl volné oblohy v bodech P pod deskou g ve výšce v nad nimi."""
    r = np.r_[np.arange(0, 8, .5), np.arange(8, 20, 1.), np.arange(20, dosah, 2.5)]
    z = np.zeros(len(P))
    shapely.prepare(g)
    f = [v ** 2 / (v ** 2 + q ** 2) for q in r]
    for a in AZ:
        for k in range(len(r) - 1):
            q = P + a * (r[k] + r[k + 1]) / 2
            z += shapely.contains_xy(g, q[:, 0], q[:, 1]) * (f[k] - f[k + 1])
    return 1 - z / len(AZ)


def main_faktor(w, h):
    F = np.ones((h, w), np.float32)
    with open(UZLY + "reseni.pkl", "rb") as f:
        R = pickle.load(f)
    H = np.load(OUT + "vyska.npy", mmap_mode="r")
    zem = lambda P: H[np.clip((P[:, 1] - Z0).astype(int), 0, H.shape[0] - 1), np.clip((P[:, 0] - X0).astype(int), 0, H.shape[1] - 1)]
    for m in R["mosty"]:
        g = m["mostovka"]
        J, I, P = policka(g, w, h, 6.)
        j = shapely.dwithin(shapely.points(P), g, 6.)
        J, I, P = J[j], I[j], P[j]
        if not len(P):
            continue
        v = m["vyska"].rozsah(P[:, 0], P[:, 1])[0] - zem(P)
        ok = v > .6                                      # u opěry je deska těsně nad svahem
        f = np.where(ok, pod_deskou(P, np.maximum(v, .6), g), np.where(shapely.contains_xy(g, P[:, 0], P[:, 1]), .12, 1.))
        F[J, I] = np.minimum(F[J, I], f)
    for q in R["pruchody"]:
        g = q["plocha"]
        J, I, P = policka(g, w, h, .5)
        j = shapely.contains_xy(g.buffer(.4), P[:, 0], P[:, 1])
        J, I, P = J[j], I[j], P[j]
        if not len(P):
            continue
        ot = shapely.union_all([shapely.LineString(e) for e in q["hrany"]]).buffer(.35)
        v = max(1.8, q["strop"] - q["pata"])
        f = np.zeros(len(P))
        for a in AZ:
            for k, p in enumerate(P):
                l = shapely.intersection(shapely.LineString([p, p + a * 30]), ot)
                if not l.is_empty and g.buffer(.6).covers(shapely.LineString([p, shapely.get_coordinates(l)[0]])):
                    r = shapely.Point(p).distance(l)
                    f[k] += v * v / (v * v + r * r)
        F[J, I] = np.minimum(F[J, I], np.maximum(f / len(AZ), .06))
    for p in R["podchody"]:
        for k in p["konce"]:
            for z in k.get("zarezy", ()):
                g = podchody.obrys(z)
                J, I, P = policka(g, w, h, .5)
                j = shapely.contains_xy(g.buffer(.5), P[:, 0], P[:, 1])
                J, I, P = J[j], I[j], P[j]
                u = (P - z["o"]) @ z["e"]
                hl = np.maximum(0, z["y1"] + 1. - np.interp(u, [b[0] for b in z["profil"]], [b[1] for b in z["profil"]]))
                s = np.zeros(len(P))
                for a in AZ:
                    r = shapely.distance(shapely.points(P), shapely.intersection(shapely.linestrings(np.stack([P, P + a * 60], 1)), g.exterior))
                    r = np.where(np.isfinite(r), r, 60)
                    s += r * r / (r * r + hl * hl + 1e-6)
                F[J, I] = np.minimum(F[J, I], s / len(AZ))
    return F


if __name__ == "__main__":
    f = main_faktor(2240, 1408)
    print("polí se zákrytem", int((f < .97).sum()), "medián", round(float(np.median(f[f < .97])), 2))
