"""Zaparkovaná auta pro aplikaci: rozpoznaná vozidla (auta5.npy) bez těch, která na snímku zrovna jedou → v2/auta0.bin.

Jedoucí auto je ve vozovce rovnoběžně s ulicí a dál od obou krajů, než kde se parkuje; provoz si aplikace dělá sama. Východní kulisy, kam
snímek 5 cm nesahá, zůstávají z první verze (auta0_v1.bin).
"""
import json
import os
import shutil

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely import STRtree

from spolecne import OUT, X0, Z0, Z1, vystup

TYP = np.dtype([("x", "<i2"), ("n", "<i2"), ("a", "u1"), ("l", "u1"), ("w", "u1"), ("c", "u1", 3)])
VYCHOD = 1428.


def bez_dvojic(R):
    """Totéž vozidlo rozpoznané dvakrát (kus na hraně dílku snímku): zůstane jistější a větší, překryv přes 12 % menšího vozu nesmí být."""
    e, n = np.c_[np.cos(R[:, 2]), -np.sin(R[:, 2])], np.c_[np.sin(R[:, 2]), np.cos(R[:, 2])]
    l, w = R[:, 3:4] / 2, np.minimum(R[:, 4:5], 2.5) / 2
    P = shapely.polygons(np.stack([R[:, :2] + e * l * s + n * w * t for s, t in ((1, 1), (1, -1), (-1, -1), (-1, 1))], 1))
    i, j = STRtree(P).query(P, predicate="intersects")
    i, j = i[i != j], j[i != j]
    k = shapely.area(shapely.intersection(P[i], P[j])) > .12 * np.minimum(shapely.area(P[i]), shapely.area(P[j]))
    vaha = R[:, 5] * np.sqrt(np.minimum(R[:, 3] * R[:, 4], 14.))
    S = {}
    for a, b in zip(i[k], j[k]):
        S.setdefault(int(a), []).append(int(b))
    zije = np.ones(len(R), bool)
    for a in sorted(S, key=lambda a: -vaha[a]):
        if zije[a]:
            zije[S[a]] = False
    return R[zije]


def main():
    if not os.path.exists(OUT + "auta0_v1.bin"):
        shutil.copy(OUT + "auta0.bin", OUT + "auta0_v1.bin")
    R = np.load(OUT + "auta5.npy")
    R = R[(R[:, 5] > .30) & (R[:, 0] > X0 + 2) & (R[:, 0] < VYCHOD) & (R[:, 1] > Z0 + 2) & (R[:, 1] < Z1 - 2)]
    with open(os.path.join(os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/"), "objekty.json"), encoding="utf-8") as f:
        kont = np.array([(q[0], -q[1]) for q in json.load(f)["trideny"]])
    R = R[(cKDTree(kont).query(R[:, :2])[0] > 2.4) | (R[:, 5] > .72)]   # kontejnery na tříděný odpad vypadají shora jako malé auto
    pred, R = len(R), bez_dvojic(R)
    print("dvakrát rozpoznaných", pred - len(R))
    P = shapely.points(R[:, :2])
    S = vystup("plochy0.pkl")
    D = np.array([s[2] for s in S if s[0] == "dum"], object)
    vd = np.zeros(len(R), bool)
    vd[STRtree(D).query(P, predicate="within")[0]] = True
    # jede: vozovka, rovnoběžně s osou, bok auta dál než 0,9 m od kraje
    V = shapely.union_all(np.array([s[2] for s in S if s[0] == "vozovka"], object), grid_size=.01)
    hr = STRtree(shapely.get_parts(shapely.boundary(shapely.get_parts(V))))
    vv = np.zeros(len(R), bool)
    vk = STRtree(shapely.get_parts(V))
    vv[vk.query(P, predicate="within")[0]] = True
    _, dk = hr.query_nearest(P, return_distance=True, all_matches=False)
    E, sm, ob = [], [], []
    for e in json.load(open(OUT + "site0.json", encoding="utf-8"))["edges"]:
        if e[10] or e[12]:                               # most, tunel, vjezd nebo ulička parkoviště
            continue
        q = np.array([(x, -n) for x, n, *_ in e[7]], float)
        E += list(shapely.linestrings(np.stack([q[:-1], q[1:]], 1)))
        d = np.diff(q, axis=0)
        sm += list(d / np.maximum(np.hypot(*d.T)[:, None], 1e-9))
        ob += [e[2]] * len(d)
    t, sm = STRtree(E), np.array(sm)
    u = np.c_[np.cos(R[:, 2]), -np.sin(R[:, 2])]
    i, d = t.query_nearest(P, max_distance=9, return_distance=True, all_matches=False)
    podel, dos = np.zeros(len(R), bool), np.full(len(R), 99.)
    podel[i[0]] = np.abs((u[i[0]] * sm[i[1]]).sum(1)) > .95
    dos[i[0]] = d
    jede = vv & podel & (dk - R[:, 4] / 2 > .9) & (dos < 7)
    # v řadě s jinými auty se nejede: soused vedle do 3,2 m nebo za sebou do 7 m ve stejné vzdálenosti od kraje
    k = STRtree(P)
    a, b = k.query(P, predicate="dwithin", distance=3.3)
    vedle = np.bincount(a[a != b], minlength=len(R)) > 0
    jede &= ~vedle
    nech = ~vd & ~jede
    R = R[nech]
    o = np.zeros(len(R), TYP)
    o["x"], o["n"] = np.round(R[:, 0] * 10), np.round(-R[:, 1] * 10)
    o["a"] = np.round(R[:, 2] % (2 * np.pi) / (2 * np.pi) * 255)
    o["l"], o["w"] = np.clip(np.round(R[:, 3] * 20), 0, 255), np.clip(np.round(R[:, 4] * 40), 0, 255)
    o["c"] = np.clip(np.round(R[:, 7:10]), 0, 255)
    s = np.fromfile(OUT + "auta0_v1.bin", TYP)
    s = s[s["x"] / 10. >= VYCHOD]
    np.concatenate([o, s]).tofile(OUT + "auta0.bin")
    print("vozidel", len(nech), "na střechách a v domech", int(vd.sum()), "jede", int((jede & ~vd).sum()), "zaparkovaných", len(o), "z toho delších než 7 m", int((R[:, 3] > 7).sum()), "východ", len(s))


if __name__ == "__main__":
    main()
