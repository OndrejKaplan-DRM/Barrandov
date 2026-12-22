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

from spolecne import DATA, OUT, X0, X1, Z0, Z1, vystup

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))   # třídy uložené v reseni.pkl

AX, AZ = -2304., -1792.
PEVNE = ("vozovka", "parkoviste", "chodnik", "zpevnena", "trat", "hriste")
KRYTE = ("dum", "stavba", "voda")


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
        if d["druh"] != "rd":
            malba(stavba, d["p"], 1, 90)
    k[(stavba > 0) & (np.abs(e) > 1.2) & (k != 1)] = 0   # hotový chodník nebo ulice vedle staveniště platí
    k[k == 3] = 1
    return k, m


def main():
    e, p = rozdil()
    k, m = vzorky(e, p)
    z = cv2.medianBlur(e, 5)
    print("rozdíl na silnicích medián %.3f, 5–95 %% %.2f až %.2f m" % (np.median(z[k == 1]), *np.percentile(z[k == 1], [5, 95])))
    zm = ((k == 1) & (np.abs(z) > .3)) | ((k == 2) & ((z < -.4) | (z > 1.25)))   # nízké kladné rozdíly na zeleni bývá tráva nebo obilí
    n, L, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(zm.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
    ok = st[:, 4] >= 240                                 # aspoň 60 m²
    for i in np.flatnonzero(ok[1:] & (st[1:, 4] < 6000)) + 1:
        x, y, w, h = st[i, :4]                           # kolmé hrany dokola = předmět (stoh panelů, plachta), ne zem
        v = np.s_[max(y - 6, 0):y + h + 6, max(x - 6, 0):x + w + 6]
        a = (L[v] == i).astype(np.uint8)
        q = z[v] * a
        if q.sum() / a.sum() < 1.2:
            continue
        kraj = (cv2.dilate(a, np.ones((9, 9), np.uint8)) > 0) & (cv2.dilate(a, np.ones((7, 7), np.uint8)) == 0)
        ok[i] = (z[v][kraj] < q.sum() / a.sum() - 1).mean() < (.6 if st[i, 4] > 1600 else .4)
    zm &= ok[L]
    klid = (k == 1) & (np.abs(z) < .22) | (k == 2) & (np.abs(z) < .25)
    # mřížka 1 m; neznámá místa doplní hladká membrána, která se s délkou 9 m vrací k nule
    f = lambda a: cv2.resize(a.astype(np.float32), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    v, w0 = f(np.where(zm, z, 0)), f(zm)
    kl = (f(klid) > .4) & (w0 < .05)
    C = np.where(w0 > .3, v / np.maximum(w0, 1e-3), 0).astype(np.float32)
    pev = (w0 > .3) | kl
    blizko = cv2.distanceTransform((w0 <= .3).astype(np.uint8), cv2.DIST_L2, 5) < 45
    a = 1 / (1 + (1 / 9.) ** 2 / 4)
    X = C.copy()
    kriz = np.float32([[0, 1, 0], [1, 0, 1], [0, 1, 0]]) * .25 * a
    nula = (~blizko & ~pev).astype(np.uint8)
    pev = pev.astype(np.uint8)
    for _ in range(500):
        X = cv2.filter2D(X, -1, kriz, borderType=cv2.BORDER_REPLICATE)
        cv2.copyTo(C, pev, X)
        X[nula > 0] = 0
    kr = np.ones(X.shape, np.float32)                    # k okraji oblasti beze změny, kulisy na ni navazují
    kr[0] = kr[-1] = 0
    kr[:, 0] = kr[:, -1] = 0
    X *= np.clip(cv2.distanceTransform((kr > 0).astype(np.uint8), cv2.DIST_L2, 5) / 25, 0, 1)
    X = cv2.GaussianBlur(X, (0, 0), .7)
    D = np.load(DATA + "vysky_dmr_1m.npy").astype(np.float32)
    i0, j0 = int(X0 - AX), int(Z0 - AZ)
    D[j0:j0 + X.shape[0], i0:i0 + X.shape[1]] += X
    np.save(OUT + "dmr_dnes.npy", D)
    np.save(OUT + "dmr_zmena.npy", X.astype(np.float16))
    n, L, st, ce = cv2.connectedComponentsWithStats((np.abs(X) > .3).astype(np.uint8))
    o = np.argsort(-st[1:, 4])[:25] + 1
    print("změněno %.1f ha v %d místech; největší:" % ((np.abs(X) > .3).sum() / 1e4, n - 1),
          [(int(X0 + ce[i][0]), int(Z0 + ce[i][1]), int(st[i, 4]), round(float(np.median(X[L == i])), 1)) for i in o])


if __name__ == "__main__":
    sys.exit(main())
