"""3. krok fasád: pravidelné rozvržení každé stěny – patra, sloupce oken a lodžií, výskyt po patrech, barvy polí.

Výstup fasady3.pkl: {(dům, stěna): popis}. Rozměry v metrech, x od levého kraje stěny, výšky od horní hrany stěny dolů.
"""
import pickle
import sys
import time
from collections import defaultdict
from multiprocessing import Pool

import cv2
import numpy as np

import fasada as F
import okna
from fasada import LW, RES, useky
from fasady2 import prumer
from spolecne import DATA, uloz, vystup

MODUL_X = .3       # krok barevných polí


def lodzie_z_hloubky(D, f, n, W, zrn):
    """Sloupce s výklenkem: jádro je hluboké, okraj se rozšíří, dokud je sloupec neklidný po celé výšce patra."""
    q = cv2.GaussianBlur(np.concatenate([D, D, D]).astype(np.float32), (0, 0), 1)[n:2 * n]
    lo = np.percentile(q, 5, 0)
    k = max(3, int(.45 / RES))
    g = np.concatenate([f, f, f]).astype(np.float32)
    kl = np.stack([g[n + i:n + i + k].mean(0) for i in range(n)]).min(0)
    kl = cv2.GaussianBlur(kl[None], (0, 0), 1.5)[0]
    zakl = float(np.median(kl))
    neklid = kl > max(.17, 1.9 * zakl)
    jadro = lo < -.29 - zrn
    if zrn > 0:                                          # jediná stěna: stačí i velmi neklidný široký pás
        jadro |= kl > max(.42, 3 * zakl)
    siroke = (lo < -.21 - zrn) | neklid | jadro
    siroke = cv2.morphologyEx(siroke.astype(np.uint8)[None], cv2.MORPH_CLOSE, np.ones((1, 5), np.uint8))[0] > 0
    o = []
    for a, c in useky(siroke):
        if jadro[a:c].sum() * RES < .5 or (c - a) * RES < 1.5:
            continue
        o.append((a, c, float(lo[a:c].min()), float(np.percentile(q[:, a:c], 95))))
    return o


def modul(w):
    for m in np.arange(.6, 7, .3):
        if abs(w - m) <= .13:
            return round(float(m), 2)
    return round(w * 20) / 20


def usporadej(O, L, n, W, P):
    """Surové obdélníky → čisté rozvržení. Vrací (podlaha_y, okna, lodžie); y podlahy v metrech pod horní hranou patra vzoru."""
    sir = W * RES
    lod = []
    for a, c, lo, hi in L:
        x0, x1 = max(0, a * RES), min(sir, c * RES)
        if x0 < .5:
            x0 = max(x0, .1)
        if x1 - x0 > 5.4:                              # dvojice lodžií s přepážkou
            m = (x0 + x1) / 2
            lod += [(x0, m - .1, lo, hi), (m + .1, x1, lo, hi)]
        else:
            lod.append((x0, x1, lo, hi))
    ok = []
    for o in O:
        if o["druh"] != "okno":
            continue
        x0, x1, y0, y1 = o["x0"], o["x1"], o["y0"], o["y1"]
        if x1 - x0 < .5 or y1 - y0 < .45 or y1 - y0 > 2.35:
            continue
        if any(min(x1, b) - max(x0, a) > .25 * (x1 - x0) for a, b, _, _ in lod):
            continue
        if x0 < .12 and x1 - x0 < .9 or x1 > sir - .12 and x1 - x0 < .9:
            continue
        if x1 - x0 < .75 and any(abs(x0 - b) < .45 or abs(x1 - a) < .45 for a, b, _, _ in lod):
            continue
        ok.append(dict(x0=x0, x1=x1, yc=(y0 + y1) / 2 % P, h=y1 - y0, sk=o["sk"]))
    if ok:
        # hlavní řada: nejčetnější svislá poloha středu oken
        yc = np.array([o["yc"] for o in ok])
        w = np.array([(o["x1"] - o["x0"]) * o["sk"] for o in ok])
        d = np.abs((yc[:, None] - yc[None] + P / 2) % P - P / 2)
        s = ((d < .28) * w[None]).sum(1)
        i = int(s.argmax())
        m = d[i] < .28
        rel = ((yc[m] - yc[i] + P / 2) % P - P / 2)
        hl = (yc[i] + float(np.average(rel, weights=w[m]))) % P
        h = float(np.average([o["h"] for o, q in zip(ok, m) if q], weights=w[m])) - .08
        h = 1.5 if 1.28 <= h <= 1.75 else round(h / .15) * .15
        h = float(np.clip(h, .6, 2.1))
        podl = (hl + h / 2 + (.9 if h <= 1.55 else max(.25, 2.4 - h))) % P
    else:
        hl, h, podl = None, 1.5, None
    out = []
    for o in ok:
        s = modul(o["x1"] - o["x0"] - .06)
        c = (o["x0"] + o["x1"]) / 2
        r = (o["yc"] - hl + P / 2) % P - P / 2
        if abs(r) < .3:
            r, hh = 0., h
        else:
            hh = float(np.clip(round((o["h"] - .08) / .15) * .15, .45, 2.1))
            hh = 1.5 if 1.3 < hh < 1.75 else hh
            r = round(r / .05) * .05
        out.append(dict(x0=round(c - s / 2, 3), x1=round(c + s / 2, 3), r=float(r), h=hh, sk=o["sk"]))
    out.sort(key=lambda o: o["x0"])
    # stejné šířky u oken, která se liší jen chybou měření
    for a in out:
        for b in out:
            sa, sb = a["x1"] - a["x0"], b["x1"] - b["x0"]
            if a is not b and 0 < abs(sa - sb) < .16 and a["sk"] < b["sk"]:
                c = (a["x0"] + a["x1"]) / 2
                a["x0"], a["x1"] = c - sb / 2, c + sb / 2
    # překryvy
    i = 0
    while i < len(out) - 1:
        if out[i]["x1"] > out[i + 1]["x0"] - .1 and abs(out[i]["r"] - out[i + 1]["r"]) < .8:
            out.pop(i if out[i]["sk"] < out[i + 1]["sk"] else i + 1)
        else:
            i += 1
    if podl is None:                                   # jen lodžie nebo slepá stěna
        podl = 0.
    return podl, hl, h, out, lod


def soumer(o, lod, W):
    return o, lod


def typy(L=None, T=None):
    """Rozvržení pro každou stěnu z průměru jejího typu."""
    if L is None:
        L, T = vystup("fasady1.pkl")
    V = {}
    for t in T:
        n, W = t["n"], t["W"]
        a = prumer(L, t)
        k = sum(min(L[c[0]]["K"], 9) for c in t["cl"])
        P = L[t["cl"][0][0]]["P"]
        lod = lodzie_z_hloubky(a["D"], a["f"], n, W, .0 if k > 12 else .08)
        f = a["f"].copy()
        for x0, x1, _, _ in lod:
            f[:, max(0, x0 - 2):x1 + 2] = 0
        O, zk = F.najdi(f, np.zeros_like(a["D"]), n, W)
        if k < 4:                                      # málo podkladů: jen výrazné obdélníky
            O = [o for o in O if o["sk"] > .2]
        r = usporadej(O, lod, n, W, P)
        for i, z, s, c in t["cl"]:
            q = L[i]
            V[q["b"], q["i"]] = dict(typ=(L[t["cl"][0][0]]["b"], L[t["cl"][0][0]]["i"]), r=r, zrc=z, pos=s, W0=W, W=q["W"], n=n, P=P, K=q["K"], sila=k, ncc=c)
    return V


def barvy_domu(X, prah=.13):
    """Shluky barev (log RGB) podle plochy; vrací paletu a přiřazení."""
    G = []
    for i in np.argsort([-x[1] for x in X]):
        c, w = X[i]
        l = np.log(np.maximum(c, .012))
        for g in G:
            if np.abs(l - g[0]).max() < prah * (1.6 if min(c.mean(), np.exp(g[0]).mean()) < .08 else 1):
                g[0] = (g[0] * g[1] + l * w) / (g[1] + w)
                g[1] += w
                g[2].append(i)
                break
        else:
            G.append([l, w, [i]])
    return G


def rozepis_steny(s, P, yp, h, okna_, lod_, typ, sila):
    """Rozvržení jedné stěny po patrech a barvy polí ze snímku: výskyt oken, viditelnost, výplň zábradlí."""
    sir, vys = s["u1"] - s["u0"], s["z1"] - s["z0"]
    im, d = okna.load(s)
    a_, ok, sh = okna.delight(im, d, s["n"])
    H, W = ok.shape
    dat = d > -2.4
    L_ = a_ @ LW
    nk = int(np.floor((vys - yp + .02) / P)) + 1    # podlahy viditelných pater: yp + k P
    nx = max(1, int(np.ceil(sir / MODUL_X)))
    zakryto = np.zeros((H, W), bool)
    def kus(x0, x1, y0, y1):
        return slice(max(0, int(y0 / RES)), max(0, int(np.ceil(y1 / RES)))), slice(max(0, int(x0 / RES)), max(0, int(np.ceil(x1 / RES))))
    for kk in range(-1, nk + 1):
        f = yp + kk * P
        for o in okna_:
            sill = f - (.9 if h <= 1.55 else max(.25, 2.4 - h)) + o["r"]
            zakryto[kus(o["x0"] - .22, o["x1"] + .22, sill - o["h"] - .15, sill + .28)] = True
    for l in lod_:
        zakryto[:, kus(l["x0"] - .35, l["x1"] + .35, 0, 1)[1]] = True
    dob = ok & dat & ~zakryto
    # výskyt oken po patrech
    G = cv2.GaussianBlur(np.abs(cv2.Sobel(np.log(np.maximum(L_, .02)).astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)) + np.abs(cv2.Sobel(np.log(np.maximum(L_, .02)).astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)), (0, 0), 1.2)
    gz = np.median(G[dob]) if dob.any() else .1
    for o in okna_:
        m, vid = [], []
        for kk in range(nk):
            f = yp + kk * P
            sill = f - (.9 if h <= 1.55 else max(.25, 2.4 - h)) + o["r"]
            q = kus(o["x0"], o["x1"], sill - o["h"], sill)
            if sill - o["h"] < .05 or sill > vys - .12 or not dat[q].size:
                m.append(-1)
                vid.append(0)
                continue
            vid.append(float((ok & dat)[q].mean()))
            m.append(float(G[q].mean() / max(gz, 1e-3)))
        o["m"], o["vid"] = m, vid
    for l in lod_:
        l["vid"] = [float((dat)[kus(l["x0"], l["x1"], yp + (kk - 1) * P, yp + kk * P)].mean()) if yp + kk * P > 1.5 else 0 for kk in range(nk)]
        c = [np.median(a_[q][(dat)[q]], 0) for q in (kus(l["x0"] + .35, l["x1"] - .35, yp + kk * P - .92, yp + kk * P - .15) for kk in range(nk)) if dat[q].size and dat[q].mean() > .6]
        l["zab"] = np.median(c, 0) if len(c) else None      # barva zábradlí lodžie
    # barvy
    pole = np.full((2 * (nk + 1), nx, 3), np.nan, np.float32)
    vaha = np.zeros((2 * (nk + 1), nx), np.float32)
    for r_ in range(2 * (nk + 1)):
        kk, pas = r_ >> 1, r_ & 1                    # pas 0 = okenní pás (0,9–2,8 m nad podlahou kk), 1 = parapet (0–0,9 m)
        f = yp + kk * P
        y0, y1 = (f - P, f - .9) if pas == 0 else (f - .9, f)
        for x_ in range(nx):
            q = kus(x_ * MODUL_X, min(sir, (x_ + 1) * MODUL_X), max(0, y0) + .04, min(vys, y1) - .04)
            m = dob[q]
            if m.sum() >= 5:
                pole[r_, x_] = np.median(a_[q][m], 0)
                vaha[r_, x_] = m.sum()
    return dict(P=P, yp=yp, h=h, nk=nk, sir=sir, vys=vys, okna=okna_, lod=lod_, pole=pole, vaha=vaha, slunce=1 - sh, jas=float(np.median((okna.lin(im) @ LW)[ok])) if ok.any() else 0., typ=typ, sila=sila, par=.9 if h <= 1.55 else max(.25, 2.4 - h), gz=float(gz))


def dum(a):
    b, V = a
    w = pickle.load(open(DATA + "fas/%d.pkl" % b, "rb"))
    out = {}
    for i, s in enumerate(w["walls"]):
        v = V.get(i)
        if v is None:
            continue
        s = F.srovnej(s)[0]                              # barvy brát ze skutečné zdi, ne z toho, co zbylo v rovině modelu
        P, n, z = v["P"], v["n"], v["zrc"]
        sir, vys = s["u1"] - s["u0"], s["z1"] - s["z0"]
        podl, hl, h, okn, lod = v["r"]
        k = v["W"] / v["W0"]
        def X(a_, b_):
            a_, b_ = a_ * k, b_ * k
            return (sir - b_, sir - a_) if z else (a_, b_)
        dy = -v["pos"] * P / n                         # vzor typu byl posunut o pos řádků
        okna_ = []
        for o in okn:
            x0, x1 = X(o["x0"], o["x1"])
            c, sw = (x0 + x1) / 2, o["x1"] - o["x0"]
            okna_.append(dict(x0=c - sw / 2, x1=c + sw / 2, r=o["r"], h=o["h"]))
        lod_ = [dict(zip(("x0", "x1"), X(l[0], l[1])), lo=l[2], hi=l[3]) for l in lod]
        yp = (podl + dy) % P if (okn or lod) else None
        if yp is None:
            yp = P
        if yp < .35:
            yp += P
        out[i] = rozepis_steny(s, P, yp, h, okna_, lod_, v["typ"], v["sila"])
    return b, out


def main():
    t0 = time.time()
    V = typy()
    D = defaultdict(dict)
    for (b, i), v in V.items():
        D[b][i] = v
    print("rozvržení", len(V), "%.0f s" % (time.time() - t0), flush=True)
    R = {}
    with Pool(2) as p:
        for b, o in p.imap_unordered(dum, list(D.items()), chunksize=6):
            for i, q in o.items():
                R[b, i] = q
    uloz("fasady3.pkl", R)
    print("hotovo", len(R), "oken/patro", sum(len(r["okna"]) for r in R.values()), "%.0f s" % (time.time() - t0))


if __name__ == "__main__":
    sys.exit(main())
