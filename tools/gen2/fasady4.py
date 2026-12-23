"""Druhé čtení fasád: stěny, kde první čtení (fasady3.py) okna nenašlo, i když je snímek ukazuje.

První čtení bere za barvu zdi nejklidnější místo každého sloupce. Ve stínu nebo u bílých rámů je tím místem sklo a mapa oken se obrátí.
Tady je zeď pás, ve kterém se barva podél celé stěny nemění (parapety mezi okny); okno je všechno, co se od něj liší. Výšku patra dává
dům: patra jednoho domu jsou stejná, takže ji stačí přečíst z jeho dobrých stěn. Pás oken delší než pět metrů se rozdělí na křídla.
Doplní fasady3.pkl (původní zůstane ve fasady3_prvni.pkl), potom pustit barvy.py.
"""
import os
import pickle
import shutil
import sys
import time
from collections import defaultdict
from multiprocessing import Pool

import cv2
import numpy as np

import fasada as F
import fasady3
from fasada import LW, RES
from spolecne import DATA, OUT, uloz, vystup

PATRA = np.arange(2.55, 3.95, .05)
NECTI = (173869, 171960, 172109)                         # haly ve filmovém areálu: mozaika z oranžových dlaždic a drobná okna bez řady, oblouková hala


def kandidati(s, kolik=3):
    """Nejpravděpodobnější výšky patra: o kolik se musí obraz stěny posunout svisle, aby se sám se sebou nejlíp kryl."""
    im, d = F.okna.load(s)
    ok = (d > -2.4).astype(np.float32)
    L = np.log(np.maximum(im.astype(np.float32).mean(2), 6.))
    L = (L - cv2.blur(L * ok, (31, 75)) / np.maximum(cv2.blur(ok, (31, 75)), .05)) * ok
    k = np.arange(int(PATRA[0] / RES), int(PATRA[-1] / RES) + 2)
    k = k[k < len(L) * .8]
    if not len(k):
        return []
    c = np.array([(L[j:] * L[:-j]).sum() / np.sqrt(max(float((L[j:] ** 2 * ok[:-j]).sum() * (L[:-j] ** 2 * ok[j:]).sum()), 1e-9)) for j in k])
    return [float(k[j] * RES) for j in np.argsort(-c)[:kolik]]


def pas_zdi(M, n):
    """První řádek půlmetrového pásu, kde se barva podél stěny mění nejméně, a barva zdi v každém sloupci."""
    g = np.percentile(np.abs(np.diff(np.log(np.maximum(M @ LW, .02)), axis=1)), 70, axis=1)
    k = max(3, int(.45 / RES))
    c = np.r_[g, g]
    i0 = int(np.argmin([c[i:i + k].mean() for i in range(n)]))
    z = np.median(np.concatenate([M, M])[i0:i0 + k], 0)
    return i0, k, cv2.medianBlur(np.float32(np.clip(z, 0, 2))[None], 5)[0]


def rozdil(M, z):
    return np.abs(np.log(np.maximum(M, .012)) - np.log(np.maximum(z, .012))[None]).mean(2)


def ostrost(f):
    """Jak zřetelný je vzor patra: při správné výšce patra se okna přes sebe kryjí a hrany jsou ostré."""
    return float(np.abs(np.diff(f, axis=0)).mean() + np.abs(np.diff(f, axis=1)).mean())


def okna(f, i0, k, n, W):
    """Obdélníky, které se liší od zdi: [(x0, x1, y0, y1, síla)] v metrech; y od horní hrany patra, vzor se po patře opakuje.
    Zkusí se několik prahů a na každém místě zůstane obdélník, který se od svého okolí liší nejvíc."""
    pas = np.concatenate([f, f])[i0:i0 + k]
    sum_ = float(np.median(pas) + 2.5 * np.median(np.abs(pas - np.median(pas))))
    g = cv2.GaussianBlur(np.concatenate([f, f, f]).astype(np.float32), (0, 0), .7)
    J = cv2.integral(np.minimum(g, 1.2))

    def prumer(x0, y0, x1, y1):
        x0, x1, y0, y1 = max(0, x0), min(W, x1), max(0, y0), min(3 * n, y1)
        return (J[y1, x1] - J[y0, x1] - J[y1, x0] + J[y0, x0]) / max(1, (x1 - x0) * (y1 - y0)), max(1, (x1 - x0) * (y1 - y0))
    K_ = []
    for t in np.unique(np.clip([max(sum_ * 1.3, u) for u in (.16, .22, .3, .4, .52)], .14, .7)):
        B = cv2.morphologyEx((g > t).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 4), np.uint8))
        B = cv2.morphologyEx(B, cv2.MORPH_OPEN, np.ones((6, 5), np.uint8))
        nc, L, st, _ = cv2.connectedComponentsWithStats(B, connectivity=4)
        for c in range(1, nc):
            x, y, w, h, a = st[c]
            if not n <= y + h / 2 < 2 * n or h > .92 * n:
                continue
            m = L[y:y + h, x:x + w] == c
            X, Y = np.flatnonzero(m.mean(0) > .45), np.flatnonzero(m.mean(1) > .45)
            if not len(X) or not len(Y):
                continue
            x0, x1, y0, y1 = x + X[0], x + X[-1] + 1, y + Y[0], y + Y[-1] + 1
            if (x1 - x0) * RES < .5 or not .45 < (y1 - y0) * RES < 2.5 or a < .55 * (x1 - x0) * (y1 - y0):
                continue
            vn, s = prumer(x0, y0, x1, y1)
            v2, s2 = prumer(x0 - 4, y0 - 4, x1 + 4, y1 + 4)
            r = vn - (v2 * s2 - vn * s) / max(s2 - s, 1)          # o kolik je obdélník jiný než pruh kolem něj
            if r > .1:
                plny = float(m[Y[0]:Y[-1] + 1, X[0]:X[-1] + 1].mean())      # slité okno s oknem není obdélník
                K_.append((r * plny ** 2 * np.sqrt(min(s * RES * RES, 6.)), x0, x1, y0, y1, vn))
    o = []
    for q in sorted(K_, reverse=True):
        if not any(min(q[2], v[2]) - max(q[1], v[1]) > 1 and min(q[4], v[4]) - max(q[3], v[3]) > 1 for v in o):
            o.append(q)
    return [(x0 * RES, x1 * RES, (y0 - n) * RES, (y1 - n) * RES, float(v), float(j)) for j, x0, x1, y0, y1, v in o]


def kridla(O):
    """Dlouhý pás oken → křídla po dvou metrech."""
    out = []
    for x0, x1, y0, y1, s, _ in O:
        k = max(1, int(round((x1 - x0) / 2.1))) if x1 - x0 > 4.2 else 1
        q = np.linspace(x0, x1, k + 1)
        out += [dict(druh="okno", x0=a + (.05 if k > 1 else 0), x1=b - (.05 if k > 1 else 0), y0=y0, y1=y1, sk=s) for a, b in zip(q[:-1], q[1:])]
    return out


def cti(s, P0, lod=(), zakryta=False):
    """Přečte jednu stěnu; P0 = výška patra z ostatních stěn domu, nebo None. Vrací (jakost, zápis pro fasady3.dum) nebo None.
    Zakrytá stěna má obraz jen někde: stačí jediné viditelné patro a porovnává se s tím, co je vidět v témž sloupci."""
    nej = None
    for P in ([] if zakryta and P0 else kandidati(s)) + ([P0] if P0 else []):
        r = F.rozbor(s, float(P))
        if r is None or r["K"] < (1 if zakryta else 2):
            continue
        n, W = r["n"], r["W"]
        i0, k, z = pas_zdi(r["M"], n)
        f = rozdil(r["M"], z)
        # díry v 3D modelu nejsou okna: na místě okna musí být obraz aspoň ve dvou třetinách pater
        vid = np.concatenate([r["vid"]] * 3)
        if np.median(np.concatenate([f, f])[i0:i0 + k]) > .22:            # vzorovaná zeď (dlaždice, kabřinec) nemá klidný pás
            continue
        videt = np.maximum(vid.max(0), 1e-3)[None] if zakryta else 1.
        O = [q for q in okna(f, i0, k, n, W) if (vid / videt)[int(q[2] / RES) + n:int(q[3] / RES) + n, int(q[0] / RES):int(q[1] / RES)].mean() > .66]
        if not O or sum(max(1, (q[1] - q[0]) / 3) for q in O) < (2 if W * RES > 7 or r["K"] < 3 else 1):      # jeden pás přes celou stěnu stačí
            continue
        # správná výška patra dá ostrý vzor a čisté obdélníky; patra jednoho domu bývají stejná
        v = ostrost(f) * sum(q[5] * np.sqrt((q[1] - q[0]) * (q[3] - q[2])) for q in O) * (1.05 if P0 and abs(P - P0) < .02 else 1.)
        if nej is None or v > nej[0]:
            nej = v, float(P), r, O
    if nej is None:
        return None
    _, P, r, O = nej
    n, W = r["n"], r["W"]
    pl = sum((q[1] - q[0]) * (q[3] - q[2]) for q in O) / (W * RES * P)
    sila = float(np.average([q[4] for q in O], weights=[(q[1] - q[0]) * (q[3] - q[2]) for q in O]))
    u = fasady3.usporadej(kridla(O), [], n, W, P)
    if u[3]:                                             # drobnosti mimo řadu oken jsou stíny a skvrny na parapetu
        A = [(o["x1"] - o["x0"]) * o["h"] for o in u[3]]
        u = u[:3] + ([o for o, v in zip(u[3], A) if not (abs(o["r"]) > .35 and v < .45 * np.median(A))],) + u[4:]
    A = [((o["x1"] - o["x0"]) * o["h"], abs(o["r"]) < .35) for o in u[3]]
    if not A or sum(v for v, k in A if k) < .6 * sum(v for v, _ in A):      # okna stojí v řadě; rozházené obdélníky jsou mozaika, stíny nebo koruny
        return None
    if lod:
        u = u[:3] + ([o for o in u[3] if not any(min(o["x1"], l["x1"]) - max(o["x0"], l["x0"]) > .3 for l in lod)], [(l["x0"], l["x1"], l["lo"], l["hi"]) for l in lod])
    return pl, sila, dict(typ=None, r=u, zrc=False, pos=0, W0=W, W=W, n=n, P=P, K=r["K"], sila=r["K"], ncc=1.)


def podil(q):
    return sum((o["x1"] - o["x0"]) * o["h"] for o in q["okna"]) / (q["sir"] * q["P"]) + .5 * sum(o["x1"] - o["x0"] for o in q["lod"]) / q["sir"]


def struktura(s):
    """Kolik je na stěně hran vůči jejímu jasu (hladký štít má pod 0,12)."""
    im, d = F.okna.load(s)
    ok = d > -2.4
    if ok.mean() < .35 or min(im.shape[:2]) < 12:
        return 0.
    g = cv2.resize(np.where(ok[..., None], im, 0).astype(np.uint8), None, fx=RES / .25, fy=RES / .25, interpolation=cv2.INTER_AREA).astype(np.float32).mean(2)
    return float((np.abs(np.diff(g, axis=0)).mean() + np.abs(np.diff(g, axis=1)).mean()) / max(g[g > 8].mean() if (g > 8).any() else 1, 14))


def dum(a):
    b, stare = a
    if b in NECTI:
        return b, {}
    with open(DATA + "fas/%d.pkl" % b, "rb") as f:
        S = pickle.load(f)["walls"]
    dobre = [(podil(q) * q["sir"] * q["vys"], q["P"]) for q in stare.values() if podil(q) > .12]
    P0 = None
    if dobre:
        o = sorted(dobre, key=lambda t: t[1])
        w = np.cumsum([t[0] for t in o])
        P0 = float(o[int(np.searchsorted(w, w[-1] / 2))][1])
    V = {}
    for i, s in enumerate(S):
        sir, vys = s["u1"] - s["u0"], s["z1"] - s["z0"]
        if sir < 3.5 or vys < 5.5 or sir * vys < 40:
            continue
        q = stare.get(i)
        p = podil(q) if q else 0.
        if p > .11 or struktura(s) < .13:
            continue
        r = cti(F.srovnej(s)[0], P0, q["lod"] if q else ())
        if r is None or r[0] < max(.09, p + .05) or r[1] < .24:
            continue
        V[i] = dict(r[2], typ=(b, i))
    return b, fasady3.dum((b, V))[1] if V else {}


def main():
    t0 = time.time()
    if not os.path.exists(OUT + "fasady3_prvni.pkl"):
        shutil.copy(OUT + "fasady3.pkl", OUT + "fasady3_prvni.pkl")
    R = vystup("fasady3_prvni.pkl")
    D = defaultdict(dict)
    for (b, i), v in R.items():
        D[b][i] = v
    if sys.argv[1:]:
        D = {b: D[b] for b in map(int, sys.argv[1:])}
    n = pl = 0
    with Pool(2) as p:
        for b, o in p.imap_unordered(dum, list(D.items()), chunksize=4):
            for i, q in o.items():
                q["druhe"] = 1
                R[b, i] = q
                n += 1
                pl += q["sir"] * q["vys"]
    print("doplněných stěn", n, "%.0f m2" % pl, "oken na patro", sum(len(q["okna"]) for q in R.values() if q.get("druhe")), "%.0f s" % (time.time() - t0))
    uloz("fasady3_zkouska.pkl" if sys.argv[1:] else "fasady3.pkl", R)


if __name__ == "__main__":
    sys.exit(main())
