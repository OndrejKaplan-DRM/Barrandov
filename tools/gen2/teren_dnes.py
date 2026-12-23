"""Terén v dnešním stavu: kde se od laserového měření terénu stavělo, ukáže to novější výškový model povrchu.

Na hladkých plochách bez stromů, aut a domů je povrch = zem. Rozdíl povrch − terén nad ±0,3 m na souvislé ploše znamená navezenou nebo
odkopanou zem; pod domy a stromy se dopočítá z okolí a do deseti metrů od poslední změřené plochy se vytratí. Mosty, podchody a střechy
garáží se nemění (ty řeší tools/uzly). Výstup dmr_dnes.npy ve stejné mřížce jako původní vysky_dmr_1m.npy.
"""
import os
import pickle
import sys

import cv2
import numpy as np
import shapely

import teren_zdi
from spolecne import DATA, OUT, X0, X1, Z0, Z1, vystup

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))   # třídy uložené v reseni.pkl

AX, AZ = -2304., -1792.
PEVNE = ("vozovka", "parkoviste", "chodnik", "zpevnena", "trat", "hriste")
KRYTE = ("dum", "stavba", "voda")
# dvory a park, které jsou na snímku z března 2025 hotové, i když se vedle ještě staví: x, z, poloměr
HOTOVE = ((-1145, 455, 34), (-1312, 688, 34), (-1340, 700, 25), (169, 212, 9))


def malba(m, g, v=1, r=0.):
    """Vybarví mnohoúhelníky do mřížky po půl metru (r = rozšíření v metrech)."""
    for q in shapely.get_parts(np.atleast_1d(g)):
        if r:
            q = q.buffer(r)
        for p in shapely.get_parts(q):
            if p.geom_type == "Polygon" and not p.is_empty:
                cv2.fillPoly(m, [np.round((np.asarray(c.coords)[:, :2] - (X0, Z0)) * 32 - 8).astype(np.int32) for c in (p.exterior, *p.interiors)], v, 8, 4)


def rozdil():
    """Povrch − terén po půl metru v oblasti."""
    P = np.load(DATA + "vysky_dmp_05m.npy", mmap_mode="r")
    R = np.load(DATA + "vysky_dmr_1m.npy", mmap_mode="r")
    i0, j0, w, h = int((X0 - AX) * 2), int((Z0 - AZ) * 2), int(X1 - X0) * 2, int(Z1 - Z0) * 2
    p = np.asarray(P[j0:j0 + h, i0:i0 + w], np.float32)
    r = np.asarray(R[j0 // 2 - 1:(j0 + h) // 2 + 1, i0 // 2 - 1:(i0 + w) // 2 + 1], np.float32)
    r = cv2.resize(r, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)[2:-2, 2:-2]
    return p - r, p


def drsnost(p, n=7):
    """Odchylka povrchu od roviny ve čtverci n × n bodů: rovná plocha i ve svahu má jen centimetry, auto, keř nebo hrana zdi desítky."""
    s = cv2.resize(p, (p.shape[1] // 32, p.shape[0] // 32), interpolation=cv2.INTER_AREA)
    q = p - cv2.resize(s, (p.shape[1], p.shape[0]), interpolation=cv2.INTER_CUBIC)
    j, t = np.full(n, 1 / n, np.float32), np.arange(n, dtype=np.float32) - n // 2
    f = lambda a, kx, ky: cv2.sepFilter2D(a, -1, kx, ky, borderType=cv2.BORDER_REPLICATE)
    v = float((t * t).mean())
    r = f(q * q, j, j) - f(q, j, j) ** 2 - f(q, t / n, j) ** 2 / v - f(q, j, t / n) ** 2 / v
    return np.sqrt(np.maximum(r, 0))


def vzorky(e, p):
    """Kde je povrch jistě zem: 1 zpevněné, 2 zeleň; 0 = neví se."""
    k, m = np.zeros(e.shape, np.uint8), np.zeros(e.shape, np.uint8)
    zem = "plochy.pkl" if os.path.exists(OUT + "plochy.pkl") else "plochy0.pkl"
    for s in sorted(vystup(zem), key=lambda q: -q[2].area):
        malba(k, s[2], 3 if s[0] == "zpevnena" else 1 if s[0] in PEVNE else 0 if s[0] in KRYTE or s[0] == "les" else 2)
    for s in vystup("plochy0.pkl"):
        if s[0] in ("dum", "stavba"):
            malba(m, s[2], 1, .8)
    R = dict(mosty=[], podchody=[], strechy=[])
    if os.path.exists(OUT + "uzly/reseni.pkl"):          # při úplně prvním sestavení uzly ještě nejsou vyřešené
        with open(OUT + "uzly/reseni.pkl", "rb") as f:
            R = pickle.load(f)
    for q in R["mosty"]:
        malba(m, q["mostovka"], 1, 2.5)
    for _, _, f, _ in vystup("mosty_navic.pkl") if os.path.exists(OUT + "mosty_navic.pkl") else ():
        g = shapely.Polygon(f[:, [0, 2]]).buffer(0)      # mosty, které 3D model města nemá (mosty_navic.py)
        if g.area > .5:
            malba(m, g, 1, 2.5)
    for q in R["podchody"]:
        malba(m, q["osa"].buffer(q["w"] / 2 + 4))
    for q in R["strechy"]:
        malba(m, q["g"], 1, 2.)
    hladke = drsnost(p) < .10
    podil = cv2.blur(hladke.astype(np.float32), (41, 41)) / np.maximum(cv2.blur((m == 0).astype(np.float32), (41, 41)), .2)
    k[(m > 0) | ~hladke | (np.abs(e) > 9)] = 0
    k[(k == 2) & (podil < np.where(e > 0, .62, .35))] = 0   # hladký flíček v křoví není zem
    stavba = np.zeros(e.shape, np.uint8)                 # staveniště: haldy a jámy tam za rok nebudou
    for d in vystup("nove_domy.pkl"):
        if d["druh"] != "rd" and d["p"].area > 150:      # dokončené domy a obchody mají kolem hotový terén
            malba(stavba, d["p"], 1, 90 if d["druh"] in ("byty", "stavba") and (d.get("rok") or 2025) >= 2024 else 20)
    for x, z, r in HOTOVE:
        malba(stavba, shapely.Point(x, z).buffer(r), 0)
    k[(stavba > 0) & (np.abs(e) > 1.2) & (k != 1)] = 0   # hotový chodník nebo ulice vedle staveniště platí
    k[k == 3] = 1
    return k, m, podil, stavba


def pruchod(X, W, kriz):
    """Průměr čtyř sousedů, který neprochází přes domy (W = 0): dvůr nad garáží a ulice pod domem mají každý svou výšku."""
    return cv2.filter2D(X * W, -1, kriz, borderType=cv2.BORDER_REPLICATE) / np.maximum(cv2.filter2D(W, -1, KRIZ, borderType=cv2.BORDER_REPLICATE), .05)


KRIZ = np.float32([[0, .25, 0], [.25, 0, .25], [0, .25, 0]])


def membrana(V, zname, W, uroven=0):
    """Hladká plocha napnutá mezi známými body; od hrubé mřížky k jemné, ať se vyplní i místa široká desítky metrů."""
    if min(V.shape) > 160 and uroven < 5:
        w = zname.astype(np.float32)
        s, f = (V.shape[1] // 2, V.shape[0] // 2), cv2.INTER_AREA
        k = cv2.resize(w, s, interpolation=f)
        X = membrana(cv2.resize(np.where(zname, V, 0).astype(np.float32), s, interpolation=f) / np.maximum(k, 1e-6), k > 0, (cv2.resize(W, s, interpolation=f) > .4).astype(np.float32), uroven + 1)
        X = cv2.resize(X, (V.shape[1], V.shape[0]), interpolation=cv2.INTER_LINEAR)
    else:
        X = np.full(V.shape, float(V[zname].mean()) if zname.any() else 0., np.float32)
    V, m = V.astype(np.float32), zname.astype(np.uint8)
    cv2.copyTo(V, m, X)
    for _ in range(60):
        X = pruchod(X, W, KRIZ)
        cv2.copyTo(V, m, X)
    return X


def main():
    e, p = rozdil()
    k, m, hladko, stavba = vzorky(e, p)
    z = cv2.medianBlur(e, 5)
    print("rozdíl na silnicích medián %.3f, 5–95 %% %.2f až %.2f m" % (np.median(z[k == 1]), *np.percentile(z[k == 1], [5, 95])))
    zm = ((k == 1) & (np.abs(z) > .3)) | ((k == 2) & ((z < -.4) | (z > 1.25)))   # nízké kladné rozdíly na zeleni bývá tráva nebo obilí
    n, L, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(zm.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
    ulice = np.zeros(e.shape, np.uint8)
    for s in vystup("plochy.pkl" if os.path.exists(OUT + "plochy.pkl") else "plochy0.pkl"):
        if s[0] == "vozovka":
            malba(ulice, s[2])
    pevny = np.bincount(L.ravel(), (zm & (ulice > 0) & (z > .8)).ravel(), n) > .85 * np.maximum(np.bincount(L.ravel(), zm.ravel(), n), 1)
    zm &= ((st[:, 4] >= 240) | (st[:, 4] >= 36) & pevny)[L]   # aspoň 60 m²; z ulice mezi stromy a auty zbývá jen úzký pruh, tam stačí 9 m²
    # vysoko nad terénem a s kolmými hranami dokola: střecha nebo předmět (stoh panelů, plachta), ne zem
    domy = np.zeros(e.shape, np.uint8)
    n, L, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx((zm & (z > 1.3)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)))
    for i in range(1, n):
        x, y, w, h = st[i, :4]
        v = np.s_[max(y - 80, 0):y + h + 80, max(x - 80, 0):x + w + 80]
        a = (L[v] == i).astype(np.uint8)
        if (domy[v] & a).any():
            continue
        u = float(np.median(z[v][a > 0]))
        if u < 2.3:
            continue                                     # nízký předmět i nízká navážka vypadají jako zem a nevadí to
        # proti skutečnému povrchu vedle, ne proti rozdílu: ulice zaměřená jako výkop má dnes okolí ve stejné výšce
        N = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
        m9 = cv2.dilate(a, N(37)) > 0
        kraj = (k[v] > 0) & (a == 0) & m9 & (cv2.dilate(a, N(9)) == 0)
        pa = cv2.dilate(np.where(a > 0, p[v], -999).astype(np.float32), N(37))
        q = (p[v] - pa)[kraj]
        if kraj.sum() > 30 and (q < -.72 * u).mean() > .3:
            _, M = cv2.connectedComponents((np.abs(z[v] - u) < 1.2).astype(np.uint8), connectivity=4)
            domy[v] |= np.isin(M, np.unique(M[(a > 0) & (M > 0)])).astype(np.uint8)
        elif st[i, 4] < 1600 and (u > 3.2 or hladko[v][a > 0].mean() < .8 and (k[v][a > 0] == 2).mean() > .5):
            zm[v] &= a == 0                              # hladký vršek křoví
    zm &= domy == 0
    zm |= (k == 2) & (z < -.22) & (z >= -.4)             # zem níž, než byla, nemůže být porost: platí i malý rozdíl
    np.save(OUT + "domy_navic.npy", domy)                # rovné střechy, které mapa jako dům nemá (dočte domy_dnes.py)
    klid = (k == 1) & (np.abs(z) < .22) | (k == 2) & (np.abs(z) < .25)
    # mřížka 1 m; neznámá místa doplní hladká membrána, která se s délkou 22 m vrací k nule a neprochází domy
    f = lambda a: cv2.resize(a.astype(np.float32), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    kriz = KRIZ / (1 + (1 / 22.) ** 2 / 4)
    dum = np.zeros(e.shape, np.uint8)
    for q in vystup("plochy0.pkl"):
        if q[0] == "dum" and q[2].area > 60:
            malba(dum, q[2])
    W = (f(dum) < .5).astype(np.float32)
    for kolo in range(4):
        v, w0 = f(np.where(zm, z, 0)), f(zm)
        kl = (f(klid) > .4) & (w0 < .05)
        C = np.where(w0 > .3, v / np.maximum(w0, 1e-3), 0).astype(np.float32)
        pev = (w0 > .3) | kl
        blizko = cv2.distanceTransform((w0 <= .3).astype(np.uint8), cv2.DIST_L2, 5) < 45
        X = C.copy()
        nula = ~blizko & ~pev
        pev = pev.astype(np.uint8)
        for _ in range(260 if kolo == 3 else 90):
            X = pruchod(X, W, kriz)
            cv2.copyTo(C, pev, X)
            X[nula] = 0
        if kolo < 3:                                     # trávník mezi navezenými cestami: tam nízký rozdíl není tráva, ale taky navážka
            u = cv2.resize(X, (z.shape[1], z.shape[0]), interpolation=cv2.INTER_LINEAR)
            zm |= (k == 2) & (z > .25) & (z <= 1.25) & (u > .2) & (z - u < .9) & (domy == 0)
    # mezi známými body nesmí zem vystoupit nad plochu, která je spojuje, ani nad naměřený povrch: jinak by po zasypaném výkopu zbyly valy
    D = np.load(DATA + "vysky_dmr_1m.npy").astype(np.float32)
    i0, j0 = int(X0 - AX), int(Z0 - AZ)
    d = D[j0:j0 + X.shape[0], i0:i0 + X.shape[1]] - 300
    zn = pev > 0
    M = membrana(d + X, zn | (nula > 0), W) - d
    X = np.where(zn, X, np.where(X > 0, np.minimum(X, np.maximum(M, 0)), np.maximum(X, np.minimum(M, 0))))
    pm = cv2.resize(cv2.erode(p, np.ones((2, 2), np.uint8)), (X.shape[1], X.shape[0]), interpolation=cv2.INTER_NEAREST) - 300
    X = np.where((X > .05) & ~zn, np.minimum(X, np.maximum(pm + .1 - d, 0)), X).astype(np.float32)
    # zem nikdy není nad naměřeným povrchem (stromy, domy i mosty ho jen zvedají): platí i tam, kde je plocha hrubá a vzorek neprošel
    strop = cv2.medianBlur(pm.astype(np.float32), 5) + .08 - d
    sk = np.hypot(cv2.Sobel(d, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(d, cv2.CV_32F, 0, 1, scale=.125))
    voda = np.zeros(e.shape, np.uint8)
    for q in vystup("plochy0.pkl"):
        if q[0] == "voda":
            malba(voda, q[2], 1, 2.)
    n, L, st, _ = cv2.connectedComponentsWithStats(((strop < X - .3) & (sk < .6) & (f(voda) < .5) & (f(stavba) < .5)).astype(np.uint8))      # výkop staveniště za rok nebude
    niz = (st[:, 4] >= 40)[L] & (L > 0)
    print("odkopáno podle stropu povrchu %.2f ha" % (niz.sum() / 1e4))
    X = np.where(cv2.dilate(niz.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, np.minimum(X, strop), X).astype(np.float32)
    kr = np.ones(X.shape, np.float32)                    # k okraji oblasti beze změny, kulisy na ni navazují
    kr[0] = kr[-1] = 0
    kr[:, 0] = kr[:, -1] = 0
    X *= np.clip(cv2.distanceTransform((kr > 0).astype(np.uint8), cv2.DIST_L2, 5) / 25, 0, 1)
    X = np.where(W > 0, cv2.GaussianBlur(X * W, (0, 0), .7) / np.maximum(cv2.GaussianBlur(W, (0, 0), .7), 1e-3), cv2.GaussianBlur(X, (0, 0), .7))
    D[j0:j0 + X.shape[0], i0:i0 + X.shape[1]] += X
    S = vystup("plochy0.pkl")
    v = np.s_[j0:j0 + X.shape[0], i0:i0 + X.shape[1]]
    d2, zdi = teren_zdi.srovnej(D[v] - 300, p - 300, [q[2] for q in S if q[0] == "dum"], [q[2] for q in S if q[0] in ("stavba", "voda")])
    print("příkop u zdi domů srovnán na %d m, %.0f m2" % (zdi, (d2 - D[v] + 300 > .3).sum()))
    D[v] = d2 + 300
    np.save(OUT + "dmr_dnes.npy", D)
    np.save(OUT + "dmr_zmena.npy", X.astype(np.float16))
    n, L, st, ce = cv2.connectedComponentsWithStats((np.abs(X) > .3).astype(np.uint8))
    o = np.argsort(-st[1:, 4])[:25] + 1
    print("změněno %.1f ha v %d místech; největší:" % ((np.abs(X) > .3).sum() / 1e4, n - 1),
          [(int(X0 + ce[i][0]), int(Z0 + ce[i][1]), int(st[i, 4]), round(float(np.median(X[L == i])), 1)) for i in o])


if __name__ == "__main__":
    sys.exit(main())
