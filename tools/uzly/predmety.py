"""Lampy, lavičky, koše, skříně a označníky, které by stály na schodech, v rampě nebo v průchodu, posune k nejbližšímu okraji.

v2/objekty0.json (původní zaměření) → web/data/objekty.json
"""
import json
import os
import pickle
import shutil

import numpy as np
import shapely
from shapely import STRtree

from zdroje import OUT

import prejezd  # noqa: E402  (cestu ke gen2 přidává zdroje)
from telesa import Telesa  # noqa: E402

W = os.environ.get("BARRANDOV_WEB", "/home/claude/barrandov/web/data/")
DRUHY = ("lampy", "lavicky", "kose", "trideny", "skrine", "busstop")


def vysky(O, V):
    """Lampám doplní výšku a počet ramen (tools/gen2/lampy.py) a přidá ty, které zaměření nezná: [x, n, úhel, druh, výška, ramen]."""
    if not os.path.exists(OUT + "lampy.pkl"):
        return
    D = pickle.load(open(OUT + "lampy.pkl", "rb"))
    v = STRtree(shapely.get_parts(V))
    hr = shapely.union_all(shapely.boundary(v.geometries))
    L = [[*l[:3], int(t), round(float(h) * 2) / 2] for l, t, h in zip(O["lampy"], D["druh"], D["vyska"])]
    for x, z, h, r in D["navic"]:                           # rameno míří k nejbližší vozovce
        q = shapely.get_coordinates(shapely.shortest_line(shapely.Point(x, z), hr))
        d = (q[1] - q[0]) * (-1 if len(v.query(shapely.Point(x, z), predicate="within")) else 1)
        L.append([x, -z, round(float(np.arctan2(-d[1], d[0])), 2), 1 if h < 11 else 2, round(h * 2) / 2])
    P = np.array([[l[0], -l[1]] for l in L])
    s = np.array([[np.cos(l[2]), -np.sin(l[2])] for l in L])
    pod = np.zeros((2, len(L)), int)                          # mezi dvěma jízdními pásy (a mezi parkovištěm a ulicí) svítí na obě strany
    for k, zn in enumerate((1, -1)):
        for m in (1.5, 2.5, 3.5, 5.):
            i, _ = v.query(shapely.points(P + s * m * zn), predicate="within")
            pod[k, i] += 1
    dve = (pod[0] >= 2) & (pod[1] >= 2) & np.array([l[3] > 0 for l in L])
    n = len(O["lampy"])
    dve[n:] = [q[3] > 1 for q in D["navic"]]
    for jm, h in (("dve", True), ("jedno", False)):
        for x, z in D[jm]:
            i = np.hypot(P[:, 0] - x, P[:, 1] - z).argmin()
            if np.hypot(*(P[i] - (x, z))) < .5:
                dve[i] = h
    O["lampy"] = [[*l, 2 if d else 1] for l, d in zip(L, dve)]
    print("lamp", len(L), "z toho nových", len(L) - n, "dvouramenných", int(dve.sum()))


def main():
    if not os.path.exists(OUT + "objekty0.json"):
        shutil.copy(W + "objekty.json", OUT + "objekty0.json")
    O = json.load(open(OUT + "objekty0.json", encoding="utf-8"))
    Z = shapely.union_all([shapely.Polygon(np.reshape(p, (-1, 2))).buffer(.05) for p in json.load(open(W + "uzly.json", encoding="utf-8"))["zakaz"]])
    kol = []                                             # průjezdný průřez tramvaje: 1,65 m od osy koleje mimo tunely
    for o in pickle.load(open(OUT + "osy.pkl", "rb")).values():
        t = np.array([str(q) for q in o["t"]]) == "."
        z = np.r_[0, np.flatnonzero(t[1:] != t[:-1]) + 1, len(t)]
        kol += [shapely.LineString(o["P"][a:b]).buffer(1.65) for a, b in zip(z[:-1], z[1:]) if t[a] and b - a > 2]
    Z = shapely.union_all([Z, *kol])
    shapely.prepare(Z)
    # vozovka: co je zaměřené do 2,6 m od kraje, stojí na chodníku (mapa a zaměření se o kus liší); uprostřed pruhu nestojí nic
    P = [q for q in pickle.load(open(OUT + "plochy.pkl", "rb"))]
    V = shapely.union_all(np.array([p for d, _, p in P if d == "vozovka"], object), grid_size=.01)
    vysky(O, V)
    vk = STRtree(shapely.get_parts(V))
    hr = shapely.get_parts(shapely.boundary(vk.geometries))
    th = STRtree(hr)
    osy = STRtree([shapely.LineString([(x, -z) for x, z, *_ in e[7]]) for e in json.load(open(W + "site.json", encoding="utf-8"))["edges"] if len(e[7]) > 1])
    ven = ze_silnice = 0
    n = pryc = 0
    for k in DRUHY:
        L = []
        for o in O[k]:
            p = shapely.Point(o[0], -o[1])
            if k != "busstop" and len(vk.query(p, predicate="within")):
                h = hr[th.nearest(p)]
                q = shapely.get_coordinates(shapely.shortest_line(p, h))
                d = q[1] - q[0]
                l = np.hypot(*d)
                if l < 2.6:
                    q = q[1] + (d / l if l > .02 else np.array([0., 0.])) * .35
                    o = [round(float(q[0]), 1), round(float(-q[1]), 1), *o[2:]]
                    p = shapely.Point(o[0], -o[1])
                    ven += 1
                elif len(osy.query(p, predicate="dwithin", distance=2.2)):
                    ze_silnice += 1
                    continue
            if Z.contains(p):
                q = shapely.get_coordinates(shapely.shortest_line(p, Z.boundary))
                d = q[1] - q[0]
                q = q[1] + d / max(np.hypot(*d), 1e-6) * .45
                if np.hypot(*d) > 6 or Z.contains(shapely.Point(q)):
                    pryc += 1
                    continue
                o = [round(float(q[0]), 1), round(float(-q[1]), 1), *o[2:]]
                n += 1
            L.append(o)
        O[k] = L
    dvoj = 0
    if os.path.exists(OUT + "troleje.pkl"):              # svítidlo na trakčním stožáru je zaměřené jako další sloup na témže místě
        st = STRtree(shapely.points(np.array(pickle.load(open(OUT + "troleje.pkl", "rb"))["stozary"], float)))
        L = [o for o in O["lampy"] if not len(st.query(shapely.Point(o[0], -o[1]), predicate="dwithin", distance=1.5))]
        dvoj, O["lampy"] = len(O["lampy"]) - len(L), L
    te, zdi = Telesa(), 0                                 # co by stálo uvnitř domu, patří před jeho zeď
    for k in DRUHY:
        u, t = te.uvnitr([o[0] for o in O[k]], [-o[1] for o in O[k]], .05 if k == "skrine" else .15)
        L = []
        for o, i, kt in zip(O[k], u, t):
            if i:
                q, d = te.ven(o[0], -o[1], kt, 0. if k == "skrine" else .45)
                zdi += 1
                if d > 5 or Z.contains(shapely.Point(q)):
                    continue
                o = [round(float(q[0]), 1), round(float(-q[1]), 1), *o[2:]]
            L.append(o)
        O[k] = L
    print("ze zdí domů ven", zdi)
    O["skrine"] = [o for o in O["skrine"] if all(np.hypot(o[0] - x, -o[1] - z) > .8 for x, z in prejezd.SKRINE)]
    if os.path.exists(W + "objekty.json"):                # mobiliář, značky, cedule a počty doplňují pozdější kroky: samostatné spuštění tohoto skriptu je nesmí smazat
        with open(W + "objekty.json", encoding="utf-8") as f:
            for k, v in json.load(f).items():
                O.setdefault(k, v)
    json.dump(O, open(W + "objekty.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("lamp na stožáru trolejí vynecháno", dvoj)
    print("posunuto", n, "vynecháno", pryc, "z vozovky na kraj", ven, "z jízdního pruhu pryč", ze_silnice)


if __name__ == "__main__":
    main()
