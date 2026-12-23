"""Průčelí předsazená před ustoupené poslední patro: lodžie a nižší patra, která 3D model města nemá.

Model města kreslí takový dům jako hranol podle posledního patra. Stěna pak stojí dva až pět metrů za skutečným průčelím, snímek na ní nic neukáže
a dům zůstane bez oken. Skutečnou rovinu najde hloubka fotogrammetrie před stěnou: zábradlí lodžií a zdi nižších pater leží v jedné rovině.
Z ní vznikne pás s vlastním snímkem průčelí (fas/89xxxx.pkl), který čtení fasád zpracuje jako každou jinou stěnu.

Pustit po změně modelu domů, potom fasady5.py a barvy.py. Výstup pasy.pkl: [dict(p, y, atika, zem, dum)], čísla domů 890000 + pořadí.
"""
import os
import pickle
import sys

import cv2
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon

from spolecne import DATA, O, OUT, X0, Z0, uloz, vystup

sys.path.insert(0, "/home/claude/barrandov/gen")
import meshview as mv  # noqa: E402
import walls  # noqa: E402

PRVNI = 890000
RES = .1                                                 # krok měření hloubky
PRESAH = 7.                                              # o kolik metrů hledat pás za konci stěny (nároží)
ATIKA = .95                                              # zábradlí terasy nad podlahou posledního patra
# Domy prohlédnuté v šikmém pohledu na fotogrammetrii (2026-12-23). Ostatní nálezy byly koruny stromů, sousední domy a obyčejné balkony.
DOMY = (170325, 170483, 170498, 170499, 170500, 170506, 229038, 172161)


def je_pas(k):
    """Je číslo domu předsazené průčelí? (950000 a výš jsou domy podle půdorysu)"""
    return PRVNI <= k < 900000


def pohled(ex, n, u0, d, y1, sir, vys, res, zmin, zmax):
    """Fotogrammetrie promítnutá na svislou rovinu: obraz a hloubka (+ = před rovinou). ex, n jsou vektory scény (x, z)."""
    e, m = np.array([ex[0], -ex[1], 0.]), np.array([n[0], -n[1], 0.])
    r = np.array(ex) * u0 + np.array(n) * d
    org = np.array([O[0] + r[0], O[1] - r[1], 300 + y1])
    p = np.array([org, org + e * sir])
    ids = mv.leaves((p[:, 0].min() - 9, p[:, 1].min() - 9, p[:, 0].max() + 9, p[:, 1].max() + 9))
    mv.fetch(ids)
    return mv.view(ids, org, e, (0, 0, -1), m, max(2, int(round(sir / res))), max(2, int(round(vys / res))), res, zmin, zmax)


def useky(m, mez):
    o, a, e = [], None, 0
    for i, v in enumerate(list(m) + [False] * (mez + 1)):
        if v:
            a, e = (i if a is None else a), i
        elif a is not None and i - e > mez:
            o.append((a, e + 1))
            a = None
    return o


def rovina(w):
    """Kde a jak daleko před stěnou modelu leží skutečné průčelí: [(u od, u do, hloubka, horní hrana, dolní hrana)] v metrech."""
    vys = w["y1"] - w["g"]
    _, Z = pohled(w["ex"], w["n"], w["u0"] - PRESAH, w["d"], w["y1"], w["sir"] + 2 * PRESAH, vys, RES, -1., 6.6)
    a, b = int(PRESAH / RES), int((PRESAH + w["sir"]) / RES)
    v = Z[:, a:b]
    if (np.abs(v) < .5).mean() > .36:                    # stěna modelu je vidět, takže stojí správně
        return []
    h, k = np.histogram(v[(v > 1.1) & (v < 6.5)], np.arange(1.1, 6.6, .2))
    g = np.convolve(h, [1, 1, 1], "same")
    if g.max() < .2 * v.size:
        return []
    c = k[int(g.argmax())] + .1
    m = np.abs(Z - c) < .4
    r = np.flatnonzero(m[:, a:b].mean(1) > .25)
    if len(r) < 6 / RES * .5 or (r[-1] - r[0]) * RES < 6:
        return []
    o = []
    for p, q in useky(m[r[0]:r[-1] + 1].mean(0) > .18, int(1.2 / RES)):
        if q <= a + 5 or p >= b - 5:
            continue
        rr = np.flatnonzero(m[:, p:q].mean(1) > .25)
        t = Z[r[0]:r[-1] + 1, p:q][m[r[0]:r[-1] + 1, p:q]]
        o.append((p * RES - PRESAH, q * RES - PRESAH, float(np.median(t)), w["y1"] - rr[0] * RES, w["y1"] - rr[-1] * RES))
    return o


def pasy(b, L, volno):
    """Pásy jednoho domu: stejně natočené kusy ve stejné rovině se spojí. L = [(stěna, nález)]."""
    G = []
    for w, (ua, ub, hl, y, dno) in sorted(L, key=lambda t: -(t[1][1] - t[1][0]) * (t[1][3] - t[1][4])):
        n, D, v = np.array(w["n"]), w["d"] + hl, (ub - ua) * (y - dno)
        for g in G:
            if n @ g["n"] > .9985 and abs(D - g["D"]) < .55:
                g["D"] = (g["D"] * g["v"] + D * v) / (g["v"] + v)
                g["v"] += v
                break
        else:
            g = dict(n=n, D=D, v=v, L=[])
            G.append(g)
        g["L"].append((w, ua, ub, y, dno, v))
    out = []
    for g in G:
        n = g["n"]
        ex = np.array([-n[1], n[0]])
        K = []                                           # úseky podél průčelí v souřadnici ex
        for w, ua, ub, y, dno, v in g["L"]:
            e = np.array(w["ex"])
            q = sorted(float((e * (w["u0"] + u) + np.array(w["n"]) * w["d"]) @ ex) for u in (ua, ub))
            K.append([q[0], q[1], w["d"] - .3, [(y, v)]])
        K.sort()
        S = []
        for k in K:
            if S and k[0] < S[-1][1] + 1. and abs(np.median([t[0] for t in S[-1][3]]) - k[3][0][0]) < 2.2:
                S[-1][1], S[-1][2] = max(S[-1][1], k[1]), min(S[-1][2], k[2])
                S[-1][3] += k[3]
            else:
                S.append(k)
        for a, c, d0, Y in S:
            y = float(np.average([t[0] for t in Y], weights=[t[1] for t in Y]))
            p = Polygon([ex * a + n * d0, ex * c + n * d0, ex * c + n * g["D"], ex * a + n * g["D"]])
            x, z = np.meshgrid(np.linspace(a + .3, c - .3, 24), np.linspace(max(d0 + .3, g["D"] - 3.), g["D"] - .3, 6))
            u = volno(ex[0] * x + n[0] * z, ex[1] * x + n[1] * z)
            if c - a < 2.2 or g["D"] - d0 > 6.2 or np.mean(u > y - 6) > .35:
                continue                                 # na tom místě už dům v modelu stojí
            out.append(dict(p=shapely.geometry.polygon.orient(p), y=y - ATIKA, atika=y, dum=b, n=n.tolist(), D=float(g["D"]), a=a, c=c, v=sum(t[1] for t in Y)))
    ven = []                                             # dvě zjištění téhož místa: zůstane to s větší plochou
    for q in sorted(out, key=lambda q: -q["v"]):
        if q["v"] > 45 and not any(shapely.intersection(q["p"], r["p"]).area > .5 * q["p"].area for r in ven):
            ven.append(q)
    return odsad(ven)


def odsad(L):
    """Dva pásy, které se v téže rovině překrývají, by problikávaly: menší ustoupí o 45 cm (menší rozdíl budovy.py zase srovná do jedné roviny)."""
    for i, q in enumerate(L):
        for r in L[:i]:
            if np.dot(q["n"], r["n"]) > .999 and abs(q["D"] - r["D"]) < .4 and min(q["c"], r["c"]) - max(q["a"], r["a"]) > .5:
                n, ex = np.array(q["n"]), np.array([-q["n"][1], q["n"][0]])
                d0 = float(min(np.asarray(q["p"].exterior.coords) @ n))
                q["D"] = r["D"] - .45
                q["p"] = shapely.geometry.polygon.orient(Polygon([ex * q["a"] + n * d0, ex * q["c"] + n * d0, ex * q["c"] + n * q["D"], ex * q["a"] + n * q["D"]]))
    return L


def teleso(q, zem):
    """Pás jako trojúhelníky scény: hranol po podlahu terasy a na jeho třech vnějších stranách zábradlí."""
    from zastavba import hranol
    p, n = q["p"], np.array(q["n"])
    ex = np.array([-n[1], n[0]])
    dno = float(np.min(zem(*np.asarray(p.exterior.coords).T))) - 1.2
    if q["atika"] - q["y"] < .05:                        # bez terasy nahoře (vlny.py)
        return hranol(p, dno, q["y"])
    s, D = .16, q["D"]
    d0 = float(min(np.asarray(p.exterior.coords) @ n))
    v = Polygon([ex * (q["a"] + s) + n * (d0 - 1), ex * (q["c"] - s) + n * (d0 - 1), ex * (q["c"] - s) + n * (D - s), ex * (q["a"] + s) + n * (D - s)])
    lem = shapely.difference(p, v)
    T = [hranol(p, dno, q["y"])] + [hranol(shapely.geometry.polygon.orient(g), q["y"], q["atika"]) for g in shapely.get_parts(lem) if g.geom_type == "Polygon" and g.area > .02]
    return np.concatenate(T)


def do_utm(t):
    return np.stack([t[..., 0] + O[0], O[1] - t[..., 2], t[..., 1] + 300], -1)


def zeme():
    H = np.load(OUT + "vyska.npy", mmap_mode="r")
    return lambda x, z: H[np.clip((np.asarray(z) - Z0).astype(int), 0, H.shape[0] - 1), np.clip((np.asarray(x) - X0).astype(int), 0, H.shape[1] - 1)]


def tela():
    """Pásy pro budovy0.nacti_vse(): {číslo: trojúhelníky v UTM}, {číslo: vlastnosti}."""
    if not os.path.exists(OUT + "pasy.pkl"):
        return {}, {}
    B, A, zem = {}, {}, zeme()
    for i, q in enumerate(vystup("pasy.pkl")):
        B[PRVNI + i] = do_utm(teleso(q, zem))
        A[PRVNI + i] = [(dict(KOD_label="bytové domy", NASTAVBA="pas", NAD=q["dum"]), [])]
    return B, A


def snimky(k, T, q, res=.08):
    """Snímky vnějších stěn pásu z fotogrammetrie ve stejném tvaru jako fas/<dům>.pkl; stěna obrácená k domu se nečte."""
    po = np.array([*T.reshape(-1, 3)[:, :2].mean(0), 0.])
    W, R, RN = walls.planes(T - po)
    out = []
    for w in W:
        for r in walls.split_runs(w):
            if r["area"] < 1.5 or r["u1"] - r["u0"] < .3:
                continue
            n, ex, tri = r["n"], r["ex"], r["tri"] + po
            m = tri.reshape(-1, 3).mean(0)[:2] - po[:2]
            if n[:2] @ m < 0:                            # pás je vypuklý, ven je pryč od středu
                n, ex = -n, -ex
            d, u = float((tri @ n).mean()), tri @ ex
            u0, u1, z0, z1 = float(u.min()), float(u.max()), float(tri[..., 2].min()), float(tri[..., 2].max())
            wd, hd = max(2, int(round((u1 - u0) / res))), max(2, int(round((z1 - z0) / res)))
            org = ex * u0 + n * d + np.array([0, 0, z1])
            p = np.array([org, org + ex * (u1 - u0)])
            ids = mv.leaves((p[:, 0].min() - 4, p[:, 1].min() - 4, p[:, 0].max() + 4, p[:, 1].max() + 4))
            mv.fetch(ids)
            im, Z = mv.view(ids, org, ex, (0, 0, -1), n, wd, hd, res, -2.6, 1.6)
            zq = np.where(Z < -100, 0, np.clip((Z + 2.6) / 4.2 * 254 + 1, 1, 255)).astype(np.uint8)
            out.append(dict(zadni=bool(n[0] * q["n"][0] - n[1] * q["n"][1] < -.5), n=n, d=d, ex=ex, u0=u0, u1=u1, z0=z0, z1=z1, area=r["area"], tri=tri, W=wd, H=hd,
                            im=cv2.imencode(".jpg", im, [1, 96])[1], z=cv2.imencode(".png", zq, [cv2.IMWRITE_PNG_COMPRESSION, 3])[1]))
    with open(DATA + "fas/%d.pkl" % k, "wb") as f:
        pickle.dump(dict(id=k, res=res, walls=out, roof=R + po, roofn=RN), f)
    return out


def main():
    from hmoty import K as KR
    from hmoty import povrch
    from nastavby import slozeny
    M = slozeny(povrch()[0])[0]
    zem = zeme()

    def volno(x, z):
        return M[np.clip(((z - Z0) / KR).astype(int), 0, M.shape[0] - 1), np.clip(((x - X0) / KR).astype(int), 0, M.shape[1] - 1)]
    okna = vystup("fasady3_druhe.pkl" if os.path.exists(OUT + "fasady3_druhe.pkl") else "fasady3.pkl")      # bez toho, co z pásů doplnilo třetí čtení
    from fasady4 import podil
    out = []
    for b in DOMY:
        L = []
        for w in vystup("budovy.pkl")["info"]:
            if w["b"] == b and w["sir"] > 2.4 and w["y1"] - w["g"] > 7:
                q = okna.get((b, w["w"]))
                if q is None or podil(q) < .13:
                    L += [(w, r) for r in rovina(w)]
        Q = pasy(b, L, volno)
        print(b, "stěn", len(L), "pásů", len(Q), ["%.0f × %.0f m, před %.1f" % (q["c"] - q["a"], q["atika"] - float(zem(q["p"].centroid.x, q["p"].centroid.y)), np.ptp(np.asarray(q["p"].exterior.coords) @ np.array(q["n"])) - .3) for q in Q])
        out += Q
    for i, q in enumerate(out):                          # dva pásy v téže rovině by se tloukly: druhý o 2,5 cm zpátky
        if any(r["dum"] == q["dum"] and np.abs(np.subtract(r["n"], q["n"])).max() < .01 and abs(r["D"] - q["D"]) < .012 and r["p"].intersection(q["p"]).area > .3 for r in out[:i]):
            q["p"], q["D"] = shapely.affinity.translate(q["p"], *(np.array(q["n"], float) * -.025)), q["D"] - .025
    import vlny
    out += vlny.pasy()
    uloz("pasy.pkl", out)
    B, _ = tela()
    for (k, T), q in zip(B.items(), out):
        snimky(k, T, q)
    print("předsazených pásů", len(out), "%.0f m2" % sum(q["p"].area for q in out))


if __name__ == "__main__":
    sys.exit(main())
