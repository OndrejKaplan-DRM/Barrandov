"""Stromy a keře z výškového modelu: výška korun = DMP − DMR mimo domy a mosty, místní maxima, průměr koruny, jehličnan × listnáč podle ortofota.

Výstup ve formátu aplikace: stromy.bin (jednotlivé stromy v obci), okolni.bin (les a krajina, dávky), kere.bin.
"""
import json
import os
import pickle
import sys

import cv2
import numpy as np
import shapely
from scipy.spatial import cKDTree

from spolecne import DATA, OUT, T, X0, X1, Z0, Z1, nacti, scena, uloz_json, vystup

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
W = "/home/claude/barrandov/web/data/"
AX, AZ = -2304., -1792.
LANA = [(449., -112., 14.)]                              # pylon a závěsy lávky: ve výškovém modelu vypadají jako koruna


KERE_RUCNE = ((-1033.2, 492.8, 2.2), (-1033, 495.6, 1.1), (-1040, 497.8, 1.9), (-1039.7, 500.4, 1.), (-1030.4, 497.4, 1.3), (-1031.9, 501.8, 1.2), (-1037.2, 507.6, 1.),
              (-1040, 509.6, 1.4), (-1027.9, 509, 1.2), (-1036, 510.8, 1.5), (-1033.5, 514.4, 1.1), (-1030, 512.4, 1.6), (-1030.6, 516, 1.), (-1035.8, 513.2, 1.3),
              (-1029.6, 493.8, 1.), (-1038.6, 494.6, 1.2))


def dal(maska):
    """Vzdálenost (body) k nejbližšímu místu, kde maska platí."""
    return cv2.distanceTransform((~maska).astype(np.uint8), cv2.DIST_L2, 5)


def nejblizsi(maska):
    """Vzdálenost a index (řádek, sloupec) nejbližšího místa, kde maska platí."""
    d, l = cv2.distanceTransformWithLabels((~maska).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    j, i = np.nonzero(maska)
    k = np.zeros(l.max() + 1, np.int64)
    k[l[j, i]] = j * maska.shape[1] + i
    return d, l, k


def koruny(pl="plochy0.pkl"):
    """Výška porostu nad zemí po půl metru (povrch − terén) mimo domy, mosty, vodu a závěsy lávky → koruny.npy."""
    P_ = np.load(DATA + "vysky_dmp_05m.npy", mmap_mode="r")
    R_ = np.load(OUT + "dmr_dnes.npy", mmap_mode="r")
    i0, j0 = int((X0 - AX) * 2), int((Z0 - AZ) * 2)
    w, h = int(X1 - X0) * 2, int(Z1 - Z0) * 2
    P = np.asarray(P_[j0:j0 + h, i0:i0 + w], np.float32)
    D = cv2.resize(np.asarray(R_[j0 // 2:(j0 + h) // 2, i0 // 2:(i0 + w) // 2], np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
    C = P - D
    # domy, mosty a okolí drátů pryč
    m, vo = np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint8)
    f = lambda c: np.round((np.asarray(c)[:, :2] - (X0, Z0)) * 2 * 16 - 8).astype(np.int32)
    for p in vystup(pl):                                 # pohled shora: i mostovky, jejichž výška by jinak vypadala jako koruna
        if p[0] in ("dum", "stavba", "voda"):
            for g in shapely.get_parts(p[2]):
                cv2.fillPoly(vo if p[0] == "voda" else m, [f(g.exterior.coords)], 1, 8, 4)
    with open(OUT + "uzly/reseni.pkl", "rb") as q:        # mostovky přesně, i ty, které technická mapa vede jako silnici
        U = pickle.load(q)
    for r in U["mosty"]:
        for g in shapely.get_parts(r["mostovka"].buffer(.6)):
            cv2.fillPoly(m, [f(g.exterior.coords)], 1, 8, 4)
    for d in U.get("dvory", ()):                         # dvůr na střeše garáže: porost se měří od jeho povrchu, ne od ulice o patro níž
        q = np.zeros((h, w), np.uint8)
        cv2.fillPoly(q, [f(d["g"].buffer(.8, join_style="mitre").exterior.coords)], 1, 8, 4)
        C[q > 0] = P[q > 0] - 300 - d["y"]
    for x, z, r in LANA:
        cv2.circle(m, (int((x - X0) * 2), int((z - Z0) * 2)), int(r * 2), 1, -1)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    C[(m > 0) | (vo > 0)] = 0
    C = np.clip(C, 0, 42)
    np.save(OUT + "koruny.npy", C.astype(np.float16))
    return C, m


def osy_cest(h, w):
    """Pruh 1,5 m kolem os cest a schodišť ze sítě chodců: tam kmen být nemůže, ani když je cesta jen vyšlapaná."""
    o = np.zeros((h, w), np.uint8)
    for e in json.load(open(OUT + "site0.json", encoding="utf-8"))["pe"]:
        if e[2] != 2 and len(e[3]) > 1:
            q = np.array([[x, -n] for x, n in e[3]])
            cv2.polylines(o, [np.round((q - (X0, Z0)) * 2 * 16 - 8).astype(np.int32)], False, 1, 3, 8, 4)
    for k in vystup("osy.pkl").values():                 # průjezdný průřez tramvaje mimo tunely: 2,5 m od osy
        t = np.array([str(q) for q in k["t"]]) == "."
        z = np.r_[0, np.flatnonzero(t[1:] != t[:-1]) + 1, len(t)]
        for a, b in zip(z[:-1], z[1:]):
            if t[a] and b - a > 2:
                cv2.polylines(o, [np.round((k["P"][a:b] - (X0, Z0)) * 2 * 16 - 8).astype(np.int32)], False, 1, 10, 8, 4)
    return o > 0


def zamerene():
    """Kmeny stromů mimo parky zaměřené v technické mapě: x, z, rok zaměření (−99 = neznámý)."""
    o = []
    for a in nacti("dtm/body.pkl"):
        if a["attributes"]["CTMTP_KOD"] == 83130 and a.get("geometry"):
            x, z = scena(np.array([a["geometry"]["x"], a["geometry"]["y"]]))
            if X0 + 1 < x < X1 - 1 and Z0 + 1 < z < Z1 - 1:
                o.append((x, z, a["attributes"].get("ROK") or -99))
    return np.array(o, float)


def kmeny(x, z, v, r, C):
    """Zaměřený kmen, nad kterým dnes stojí koruna, je přesnější než její nejvyšší bod: strom se přesune na něj.

    Kde koruna není, strom od zaměření zmizel (pokácený), jen zaměřený po roce 2015 je nejspíš mladý; kde je a model tam strom nemá, přidá se."""
    M = zamerene()
    i, j = ((M[:, 0] - X0) * 2).astype(int), ((M[:, 1] - Z0) * 2).astype(int)
    vk = np.array([C[max(0, b - 2):b + 3, max(0, a - 2):a + 3].max() for a, b in zip(i, j)])
    zije = vk > 2.2
    st = dict(zaměřených=len(M), stojí=int(zije.sum()), podle_roku={})
    for a, b in ((1990, 2002), (2002, 2007), (2007, 2012), (2012, 2017), (2017, 2027)):
        q = (M[:, 2] >= a) & (M[:, 2] < b)
        if q.sum() > 20:
            st["podle_roku"]["%d–%d" % (a, b - 1)] = (int(q.sum()), round(float(zije[q].mean()), 2), round(float(np.median(vk[q & zije])), 1))
    mlady = ~zije & (M[:, 2] >= 2015)                    # zasazený nedávno: tak malou korunu výškový model nevidí
    st["mladých"] = int(mlady.sum())
    vk = np.where(mlady, 2.6 + np.random.default_rng(7).random(len(M)) * 1.1, vk)
    zije |= mlady
    M, vk = M[zije], vk[zije]
    t = cKDTree(np.c_[x, z])
    vzat = np.zeros(len(x), bool)
    pres = 0
    novy = []
    for q, h in sorted(zip(M[:, :2].tolist(), vk), key=lambda a: -a[1]):
        k = [k for k in t.query_ball_point(q, 4.5) if not vzat[k] and np.hypot(x[k] - q[0], z[k] - q[1]) < max(1.7, .75 * r[k])]
        if k:
            k = min(k, key=lambda k: np.hypot(x[k] - q[0], z[k] - q[1]))
            x[k], z[k], vzat[k] = q[0], q[1], True
            pres += 1
        else:
            novy.append((q[0], q[1], float(h), float(np.clip(.16 * h + .6, .8, 3.2))))
    st.update(přesunuto=pres, přidáno=len(novy))
    n = np.array(novy, float).reshape(-1, 4)
    pevny = np.r_[vzat, np.ones(len(n), bool)]
    return np.r_[x, n[:, 0]], np.r_[z, n[:, 1]], np.r_[v, n[:, 2]], np.r_[r, n[:, 3]], pevny, st


def main():
    C, m = koruny()
    h, w = C.shape
    tr = np.load(OUT + "trida.npy")[:h, :w] - 1
    # sloupy, lampy a auta: vysoké jen v pár bodech
    C2 = cv2.morphologyEx(C, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    G = cv2.GaussianBlur(C2, (0, 0), 1.1)
    voz = np.isin(tr, [T["vozovka"], T["parkoviste"], T["trat"]])
    les = tr == T["les"]
    # místní maxima s oknem podle výšky
    M = np.zeros((h, w), bool)
    for lo, hi, r in ((2.6, 6, 2), (6, 11, 3), (11, 17, 5), (17, 25, 7), (25, 50, 8)):
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        M |= (G >= cv2.dilate(G, k) - 1e-6) & (G >= lo) & (G < hi)
    n, L, _, c = cv2.connectedComponentsWithStats(M.astype(np.uint8), connectivity=8, ltype=cv2.CV_32S)
    j, i = c[1:, 1].round().astype(int), c[1:, 0].round().astype(int)
    del L, M
    v = np.maximum(G[j, i], C2[j, i])
    # průměr koruny: plocha povodí nad polovinou výšky
    zn = np.zeros((h, w), bool)
    zn[j, i] = True
    d, l, k = nejblizsi(zn)
    q = np.zeros(h * w, np.int32)
    q[j * w + i] = np.arange(1, len(i) + 1)
    kdo = q[k][l]
    del l, q, zn
    ok = (G > .45 * np.r_[0, v].astype(np.float32)[kdo]) & (d < 14)
    A = np.bincount(kdo[ok], minlength=len(i) + 1)[1:] * .25
    r = np.clip(np.sqrt(A / np.pi), .7, 7.5)
    # v lese jen každý, který má odstup; na vozovce jen koruna z kraje
    x, z = X0 + (i + .5) / 2, Z0 + (j + .5) / 2
    ny = voz[j, i] & (v < 5) | (A < 1.4)
    x, z, v, r, les_, i, j = (q[~ny] for q in (x, z, v, r, les[j, i], i, j))
    del kdo, ok
    x, z, v, r, pevny, st = kmeny(x, z, v, r, C)
    print("kmeny ze zaměření:", st)
    uloz_json("stromy_rok.json", st)
    i, j = np.clip(((x - X0) * 2).astype(int), 0, w - 1), np.clip(((z - Z0) * 2).astype(int), 0, h - 1)
    # kmen nestojí na vozovce, v domě ani uprostřed cesty: posunout do nejbližší zeleně (do 3,5 m); zaměřené kmeny zůstávají
    tvrde = voz | (m > 0)
    zak = tvrde | np.isin(tr, [T[k] for k in ("chodnik", "zpevnena", "mlat", "hriste") if k in T]) | osy_cest(h, w)
    d2, l, k = nejblizsi(~zak)
    dz = d2[j, i] / 2
    ix = k[l[j, i]]
    pos = zak[j, i] & (~pevny & (dz < 3.5) | pevny & tvrde[j, i] & (dz < 1.2))
    x = np.where(pos, X0 + (ix % w + .5) / 2, x)
    z = np.where(pos, Z0 + (ix // w + .5) / 2, z)
    je = pos | ~tvrde[j, i]
    del l, d2
    x, z, v, r = (q[je] for q in (x, z, v, r))
    i, j = np.clip(((x - X0) * 2).astype(int), 0, w - 1), np.clip(((z - Z0) * 2).astype(int), 0, h - 1)
    les_ = les[j, i]
    # jehličnan: v jarním snímku tmavě zelená koruna
    con = np.zeros(len(x), bool)
    zel = np.zeros(len(x), np.float32)
    for a in range(21):
        for b in range(12):
            im = cv2.imread(DATA + "orto10/z_%d_%d.jpg" % (a, b))
            if im is None:
                continue
            ox, oz = -1843.2 + 204.8 * a, -1228.8 + 204.8 * b
            s = np.flatnonzero((x >= ox) & (x < ox + 204.8) & (z >= oz) & (z < oz + 204.8))
            if not len(s):
                continue
            g = cv2.resize(im, (512, 512), interpolation=cv2.INTER_AREA).astype(np.float32)
            g = cv2.GaussianBlur(g, (0, 0), 1.6)
            q = g[np.clip(((z[s] - oz) * 2.5).astype(int), 0, 511), np.clip(((x[s] - ox) * 2.5).astype(int), 0, 511)]
            B_, G_, R_c = q.T
            jas = q.mean(1)
            con[s] = (G_ > R_c * 1.03) & (jas < 88) & (jas > 22) & (G_ > B_ * 1.02) & (v[s] / np.maximum(r[s], .5) > 2.1)
            zel[s] = np.clip((G_ - R_c) / (jas + 8) * 3 + .4, 0, 1)
    print("stromů", len(x), "v lese", int(les_.sum()), "jehličnanů", int(con.sum()), "výška med %.1f, koruna %.1f m" % (np.median(v), np.median(r)))
    # rozdělení: v obci a kolem cest jednotlivě, hluboký les a krajina do dávek
    cesty = np.isin(tr, [T["vozovka"], T["chodnik"], T["parkoviste"], T["trat"], T["dum"]])
    dc = dal(cesty)[j, i] / 2
    mesto = (np.abs(x - 0) < 1150) & (z > -700) & (z < 760)
    bl = mesto & (~les_ | (dc < 45)) | ~les_ & (dc < 22)
    rng = np.random.default_rng(4)
    rid = ~les_ | (dc < 30) | (rng.random(len(x)) < np.clip(r / 2.6, .3, 1))
    H = np.load(OUT + "vyska.npy", mmap_mode="r")
    s = np.flatnonzero(bl)
    b = np.zeros(len(s), dtype=[("x", "<i2"), ("n", "<i2"), ("h", "u1"), ("r", "u1"), ("k", "u1"), ("t", "u1")])
    b["x"], b["n"] = np.round(x[s] * 10), np.round(-z[s] * 10)
    b["h"], b["r"] = np.clip(np.round(v[s] * 8), 16, 255), np.clip(np.round(r[s] * 20), 0, 255)
    b["k"], b["t"] = con[s], np.round(zel[s] * 255)
    b.tofile(W + "stromy.bin")
    s = np.flatnonzero(~bl & rid)
    # za hranicí oblasti zůstávají stromy z první verze
    import os
    zal = OUT + "okolni_v1.bin"
    if not os.path.exists(zal):
        open(zal, "wb").write(open(W + "okolni.bin", "rb").read())
    dt = [("x", "<i2"), ("n", "<i2"), ("y", "<i2"), ("h", "u1"), ("r", "u1")]
    o1 = np.fromfile(zal, dt)
    ox, oz = o1["x"] / 10., -o1["n"] / 10.
    o1 = o1[(ox < X0) | (ox > X1) | (oz < Z0) | (oz > Z1)]
    o = np.zeros(len(s), dt)
    o["x"], o["n"] = np.round(x[s] * 10), np.round(-z[s] * 10)
    o["y"] = np.round(np.asarray(H)[np.clip((z[s] - Z0).astype(int), 0, H.shape[0] - 1), np.clip((x[s] - X0).astype(int), 0, H.shape[1] - 1)] * 50)
    o["h"], o["r"] = np.clip(np.round(v[s] * 6), 0, 254) // 2 * 2 + con[s], np.clip(np.round(r[s] * 20), 0, 255)
    o1["h"] = o1["h"] // 2 * 2 + (rng.random(len(o1)) < .13)
    o = np.concatenate([o, o1])
    o.tofile(W + "okolni.bin")
    # keře a živé ploty: souvislé plochy 0,5–2,4 m
    kd = dal(tr == T["dum"]) / 2
    K = ((C2 > 1.0) | (C2 > .6) & (kd < 13)) & (C2 < 2.8) & ~cesty & (tr != T["pole"]) & (cv2.dilate((C2 > 3).astype(np.uint8), np.ones((3, 3), np.uint8)) == 0)
    K = cv2.morphologyEx(K.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    k = np.zeros_like(K)
    kj, ki = np.nonzero(K)
    pr = rng.permutation(len(kj))
    obs = np.zeros((h // 2 + 1, w // 2 + 1), bool)
    vy = []
    for q in pr:                                         # řídké rovnoměrné rozmístění, nejvýš jeden keř na metr
        a, e = kj[q] // 2, ki[q] // 2
        if not obs[a, e]:
            obs[a, e] = True
            vy.append(q)
    kj, ki = kj[vy], ki[vy]
    dcc = dal(cesty)[kj, ki] / 2
    kx, kz, kv = X0 + (ki + rng.random(len(ki))) / 2, Z0 + (kj + rng.random(len(kj))) / 2, C2[kj, ki]
    s = (dcc < 26) & (dcc > np.maximum(.25, .4 * kv)) & (rng.random(len(kx)) < np.where(dcc < 9, .75, .35))    # koruna keře nesahá přes chodník
    b = np.zeros(int(s.sum()), dtype=[("x", "<i2"), ("n", "<i2"), ("h", "u1"), ("t", "u1")])
    b["x"], b["n"], b["h"], b["t"] = np.round(kx[s] * 10), np.round(-kz[s] * 10), np.clip(np.round(kv[s] * 100), 50, 255), rng.integers(0, 256, int(s.sum()))
    r = np.zeros(len(KERE_RUCNE), b.dtype)               # keře, které měření nevidí: skalka s jezírky ve vnitrobloku
    for q, (x_, z_, v_) in zip(r, KERE_RUCNE):
        q["x"], q["n"], q["h"], q["t"] = round(x_ * 10), round(-z_ * 10), min(255, round(v_ * 100)), rng.integers(0, 256)
    b = np.concatenate([b, r])
    b.tofile(W + "kere.bin")
    uloz_json("pocty_stromy.json", dict(stromy=int(bl.sum()) + len(o), kere=len(b)))
    print("jednotlivě", int(bl.sum()), "v dávkách", len(o), "keřů", len(b))


if __name__ == "__main__":
    sys.exit(main())
