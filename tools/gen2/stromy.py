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

import koruny_leto as KL
import kulisy_film
import lesy
from spolecne import DATA, OUT, T, X0, X1, Z0, Z1, nacti, scena, uloz_json, vystup
from telesa import Telesa

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
W = "/home/claude/barrandov/web/data/"
AX, AZ = -2304., -1792.
LANA = [(449., -112., 14.)]                              # pylon a závěsy lávky: ve výškovém modelu vypadají jako koruna


# mladé stromy v dlážděných kruzích, mřížích a záhonech parkovišť: korunu bez listí výškový model nevidí, na snímku 5 cm je i se stínem
MLADE = ((-1051, 269), (-1062.7, 278.5), (-1073.3, 289.3), (-1090.7, 321.5), (-1088.5, 339), (-1022.6, 332.9), (-1015.5, 338.4), (-1021.8, 339.2), (-1020.8, 345.3),
         (-1013.7, 350.7), (-1020, 351.5), (-871.9, 586.6), (-676.5, 270.7), (-671, 302.3), (-653.1, 329.5), (-647.6, 277.9), (-628.7, 287.2), (-634.5, 287.9),
         (-640.3, 288.7), (-612.4, 310.6), (-621.6, 316.6), (-627.4, 317.4), (-633.4, 318.1), (-639.3, 318.9), (-645.3, 319.7), (-610.6, 323.8), (-616.8, 324.6),
         (-622.8, 325.5), (-107.4, 2.8), (410.9, 26.5), (433.2, 37.2), (404.1, 41), (433.7, 54.9), (397.1, 55.8), (426.1, 57.6), (417, 60.8), (409.4, 63.5), (439.4, 70.8),
         (431.8, 73.5), (422.7, 76.7), (417.6, 78.5), (410, 81.2), (481.6, 19.8), (472.6, 23.1), (465, 25.9), (456, 29))
# záhony osázené nízkými keři: body, ve kterých leží
ZAHONY = ((-1193, 345.8), (-1167.5, 365.8), (-1171.6, 615), (-871.9, 586.6), (-797.4, 613.2), (-807.4, 614.4), (-817.3, 615.7), (-827.2, 617), (-803.5, 625), (-815.9, 626.6),
          (-828.3, 628.3), (-332.8, -486.2), (-237.6, -4.9), (-179.4, 97.4), (-114.1, 365.1), (-107.6, 377.5), (195.3, 86.2), (410.9, 26.5), (404.1, 41), (397.1, 55.8),
          (423.5, 25), (453, 12), (1168.6, 987.5))
KERE_RUCNE = ((-1033.2, 492.8, 2.2), (-1033, 495.6, 1.1), (-1040, 497.8, 1.9), (-1039.7, 500.4, 1.), (-1030.4, 497.4, 1.3), (-1031.9, 501.8, 1.2), (-1037.2, 507.6, 1.),
              (-1040, 509.6, 1.4), (-1027.9, 509, 1.2), (-1036, 510.8, 1.5), (-1033.5, 514.4, 1.1), (-1030, 512.4, 1.6), (-1030.6, 516, 1.), (-1035.8, 513.2, 1.3),
              (-1029.6, 493.8, 1.), (-1038.6, 494.6, 1.2))


def zahony(rng):
    """Keře v osázených záhonech po 0,9 m: [(x, z, výška)]."""
    P = np.array([q for d, _, q in vystup("plochy.pkl") if d == "trava" and q.area < 60], object)
    t, o = shapely.STRtree(P), []
    for b in ZAHONY:
        for i in t.query(shapely.Point(b), predicate="intersects"):
            q = P[i].buffer(-.35)
            x0, z0, x1, z1 = P[i].bounds
            X = np.stack(np.meshgrid(np.arange(x0, x1, .9), np.arange(z0, z1, .9)), -1).reshape(-1, 2)
            X += rng.uniform(-.2, .2, X.shape)
            o += [(x, z, rng.uniform(.45, .85)) for x, z in X[shapely.contains_xy(q, X[:, 0], X[:, 1])]]
    return o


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
    for q in (q for q in vystup("domy_dnes.pkl")["casti"] if not q.get("pryc")):     # domy z měření, které mapa nemá
        cv2.fillPoly(m, [f(q["p"].exterior.coords)], 1, 8, 4)
    with open(OUT + "uzly/reseni.pkl", "rb") as q:        # mostovky přesně, i ty, které technická mapa vede jako silnici
        U = pickle.load(q)
    for r in U["mosty"]:
        for g in shapely.get_parts(r["mostovka"].buffer(.6)):
            cv2.fillPoly(m, [f(g.exterior.coords)], 1, 8, 4)
    for d in U.get("dvory", ()):                         # dvůr na střeše garáže: porost se měří od jeho povrchu, ne od ulice o patro níž
        q = np.zeros((h, w), np.uint8)
        cv2.fillPoly(q, [f(d["g"].buffer(.8, join_style="mitre").exterior.coords)], 1, 8, 4)
        C[q > 0] = P[q > 0] - 300 - d["y"]
        D[q > 0] = 300 + d["y"]
    for p in Telesa().polygony():                        # tělesa domů tam, kde přesahují půdorys z mapy
        cv2.fillPoly(m, [f(p.exterior.coords)], 1, 8, 4)
    for g in shapely.get_parts(kulisy_film.pudorysy()):   # filmové kulisy: střechy a zdi, ne koruny
        cv2.fillPoly(m, [f(g.exterior.coords)], 1, 8, 4)
    for x, z, r in LANA:
        cv2.circle(m, (int((x - X0) * 2), int((z - Z0) * 2)), int(r * 2), 1, -1)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    C[(m > 0) | (vo > 0)] = 0
    C = np.clip(C, 0, 42)
    np.save(OUT + "koruny.npy", C.astype(np.float16))
    return C, m, D - 300


def osy_cest(h, w):
    """Pruh 1,5 m kolem os cest a schodišť ze sítě chodců: tam kmen být nemůže, ani když je cesta jen vyšlapaná.
    Platí celá síť z posledního běhu (../uzly/site.py): lesní a turistické cesty v základní síti ještě nejsou."""
    o = np.zeros((h, w), np.uint8)
    f = W + "site.json"
    for e in json.load(open(f if os.path.exists(f) else OUT + "site0.json", encoding="utf-8"))["pe"]:
        if e[2] != 2 and len(e[3]) > 1:
            q = np.array([[x, -n] for x, n in e[3]])
            cv2.polylines(o, [np.round((q - (X0, Z0)) * 2 * 16 - 8).astype(np.int32)], False, 1, 3, 8, 4)
    return o > 0


def zastavky(h, w):
    """Nástupiště, zářezy, rampa a schodiště tramvajových zastávek: nic tu neroste."""
    import koleje
    import stanice_tvary as St
    V = koleje.tvary()
    g = shapely.union_all([V.bez_nateru().buffer(.6)] + [V.schody(jm)["obrys"].buffer(.8) for jm in St.SCHODY])
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.round((shapely.get_coordinates(p.exterior) - [X0, Z0]) * 32).astype(np.int32) for p in shapely.get_parts(g)], 1, cv2.LINE_8, 4)
    return m > 0


def prujezd(h, w):
    """Průjezdný průřez tramvaje mimo tunely (2,5 m od osy): odsud pryč i kmeny ze zaměření."""
    o = np.zeros((h, w), np.uint8)
    for k in vystup("osy.pkl").values():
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
    C, m, zem05 = koruny()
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
    t, g = cKDTree(np.c_[x, z]), np.random.default_rng(8)
    mlade = np.array([q for q in MLADE if t.query(q)[0] > 1.6])
    k = len(mlade)
    x, z, v, r, pevny = (np.r_[a, b] for a, b in ((x, mlade[:, 0]), (z, mlade[:, 1]), (v, 4.3 + g.random(k)), (r, 1.35 + .3 * g.random(k)), (pevny, np.ones(k, bool))))
    print("kmeny ze zaměření:", st, "mladých v záhonech", k)
    uloz_json("stromy_rok.json", st)
    i, j = np.clip(((x - X0) * 2).astype(int), 0, w - 1), np.clip(((z - Z0) * 2).astype(int), 0, h - 1)
    # kmen nestojí na vozovce, na jejím obrubníku, v domě ani uprostřed cesty: posunout do nejbližší zeleně (do 3,5 m); zaměřené kmeny zůstávají
    zast = zastavky(h, w)
    tvrde = voz | (m > 0) | prujezd(h, w) | zast
    zak = tvrde | np.isin(tr, [T[k] for k in ("chodnik", "zpevnena", "mlat", "hriste") if k in T]) | osy_cest(h, w)
    kraj = cv2.distanceTransform((~voz).astype(np.uint8), cv2.DIST_L2, 5) / 2
    d2, l, k = nejblizsi(~zak & (kraj > .8))
    dz = d2[j, i] / 2
    ix = k[l[j, i]]
    pos = zak[j, i] & (~pevny & (dz < 3.5) | pevny & tvrde[j, i] & (dz < 1.6)) | ~zak[j, i] & ~pevny & (kraj[j, i] < .7) & (dz < 1.6)
    x = np.where(pos, X0 + (ix % w + .5) / 2, x)
    z = np.where(pos, Z0 + (ix // w + .5) / 2, z)
    je = pos | ~tvrde[j, i]
    del l, d2, kraj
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
    # koruna v listí: šířka podle letního modelu a stromy, které jarní model bez listí nevidí
    L = KL.leto(C, m, zem05, voz)
    HL, K = np.maximum(C2, L), ((C2 > 2.4) | (L > 2.4)) & (m == 0)
    del zem05
    mimo, gl = ~les & (m == 0), np.random.default_rng(9)
    KL.mira("koruny z jara", x, z, r, K, les, mimo)
    v = np.maximum(v, np.minimum(cv2.dilate(HL, np.ones((3, 3), np.uint8))[j, i], 1.3 * v + 1))
    r = KL.polomery(x, z, v, r, HL, K, nejblizsi)
    r = np.where(con, np.minimum(r, .32 * v), r)
    for mez, kde in ((1.15, mimo), (1.9, les)):
        for _ in range(2):
            n = KL.dopln(x, z, r, HL, K & kde, zak, mez)
            x, z, v, r = (np.r_[a, b] for a, b in zip((x, z, v, r), n))
            con, zel = np.r_[con, np.zeros(len(n[0]), bool)], np.r_[zel, .35 + .4 * gl.random(len(n[0]))].astype(np.float32)
    cesty = np.isin(tr, [T["vozovka"], T["chodnik"], T["parkoviste"], T["trat"], T["dum"]])
    dcc_ = dal(cesty)
    x, z, v, r, con, zel = lesy.zahusti(x, z, v, r, con, zel, les, K, HL, zak, dcc_, np.random.default_rng(21))
    i, j = KL.znacky(x, z, h, w)
    les_ = les[j, i]
    # jehličnan má větve až k zemi: u cesty a u zdi je koruna jen tak široká, kolik je místa; listnáč nesahá do domu
    dc = dal(np.isin(tr, [T[k] for k in ("vozovka", "chodnik", "parkoviste", "trat", "dum")]) | osy_cest(h, w))[j, i] / 2
    r = np.where(con, np.minimum(r, np.maximum(dc + .25, .8)), np.minimum(r, np.maximum(dal(tr == T["dum"])[j, i] / 2 + .8, .8)))
    KL.mira("koruny v létě", x, z, r, K, les, mimo)
    np.save(OUT + "porost.npy", K)                       # pro sondu chodce: kde má být shora koruna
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
    K_les = K
    K = ((C2 > 1.0) | (L > 1.3) | (C2 > .6) & (kd < 13)) & (C2 < 2.8) & (L < 2.8) & ~cesty & (tr != T["pole"]) & (cv2.dilate((HL > 3).astype(np.uint8), np.ones((3, 3), np.uint8)) == 0)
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
    kx, kz, kv = X0 + (ki + rng.random(len(ki))) / 2, Z0 + (kj + rng.random(len(kj))) / 2, HL[kj, ki]
    s = (dcc < 26) & (dcc > np.maximum(.25, .4 * kv)) & (rng.random(len(kx)) < np.where(dcc < 9, .75, .35))    # koruna keře nesahá přes chodník
    b = np.zeros(int(s.sum()), dtype=[("x", "<i2"), ("n", "<i2"), ("h", "u1"), ("t", "u1")])
    b["x"], b["n"], b["h"], b["t"] = np.round(kx[s] * 10), np.round(-kz[s] * 10), np.clip(np.round(kv[s] * 100), 50, 255), rng.integers(0, 256, int(s.sum()))
    rk = [*KERE_RUCNE, *zahony(rng)]                       # keře, které měření nevidí: skalka s jezírky ve vnitrobloku a osázené záhony
    r = np.zeros(len(rk), b.dtype)
    for q, (x_, z_, v_) in zip(r, rk):
        q["x"], q["n"], q["h"], q["t"] = round(x_ * 10), round(-z_ * 10), min(255, round(v_ * 100)), rng.integers(0, 256)
    p, ne = lesy.podrost(les, zak, K_les, dcc_, np.random.default_rng(22))
    q = np.zeros(len(p), b.dtype)
    q["x"], q["n"], q["h"], q["t"] = np.round(p[:, 0] * 10), np.round(-p[:, 1] * 10), np.round(p[:, 2] * 100), rng.integers(0, 256, len(p))
    b = np.concatenate([b, r, q])
    kj, ki = np.clip((-b["n"] / 10 - Z0) * 2, 0, h - 1).astype(int), np.clip((b["x"] / 10 - X0) * 2, 0, w - 1).astype(int)
    b = b[~zast[kj, ki] & (dal(osy_cest(h, w))[kj, ki] / 2 > .45 * b["h"] / 100)]       # keř nezavře cestu, ani vyšlapanou v lese
    b.tofile(W + "kere.bin")
    # okraj lesa je vidět i z dálky, kam jednotlivé keře nedosáhnou: každý čtvrtý keř okraje jde mezi okolní stromy (koruna širší než vysoká)
    p = p[:ne][::4]
    q = np.zeros(len(p), dt)
    q["x"], q["n"] = np.round(p[:, 0] * 10), np.round(-p[:, 1] * 10)
    q["y"] = np.round(np.asarray(H)[np.clip((p[:, 1] - Z0).astype(int), 0, H.shape[0] - 1), np.clip((p[:, 0] - X0).astype(int), 0, H.shape[1] - 1)] * 50)
    q["h"], q["r"] = np.round(p[:, 2] * 1.25 * 6).astype(int) // 2 * 2, np.clip(np.round(p[:, 2] * 1.05 * 20), 0, 255)
    o = np.concatenate([o, q])
    o.tofile(W + "okolni.bin")
    uloz_json("pocty_stromy.json", dict(stromy=int(bl.sum()) + len(o), kere=len(b)))
    print("jednotlivě", int(bl.sum()), "v dávkách", len(o), "keřů", len(b))


if __name__ == "__main__":
    sys.exit(main())
