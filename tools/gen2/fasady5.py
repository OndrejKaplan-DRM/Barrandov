"""Třetí čtení fasád: průčelí předsazená před ustoupené patro (pasy.py) a stěny, které první dvě čtení nechala prázdné.

Prázdné zůstaly ze tří důvodů: skutečná zeď leží vedle roviny modelu (snímek je pak „mimo hloubku“), z celé stěny je vidět jediné patro
(zbytek kryje předsazená část domu) nebo je viditelná jen část šířky. Rovina se posune podle vrcholu hloubek, patro se přečte i samotné
a zakrytá patra dostanou stejná okna. Hladký štít zůstane štítem: musí být vidět okna, ne jen spáry dlaždic.
Doplní fasady3.pkl (stav po druhém čtení zůstane ve fasady3_druhe.pkl), potom pustit barvy.py.
fasady3_jine.pkl je druhá sada téhož čtení bez srovnání roviny (BEZ_SROVNANI=1 při fasady1, 3 a 4): skupiny podobných stěn vyjdou jinak
a u každé stěny vyhraje rozvržení, které lépe sedí na snímek.
"""
import os
import pickle
import shutil
import sys
import time
import warnings
from collections import defaultdict
from multiprocessing import Pool

import cv2
import numpy as np

import fasada as F
import fasady1
import fasady3
import fasady4
import fasady_rucne as T
import okna
from fasada import LW, RES, srovnej
from fasady_shoda import lepsi
from pasy import PRVNI
from spolecne import DATA, O, OUT, uloz, vystup

warnings.simplefilter("ignore")


DIL = 10000                                              # stěna + DIL · m = její m-tý vodorovný díl odshora (jen odečtené okem)
NE = {(171937, 4)}                                       # z průčelí jsou vidět jen koruny stromů


def prouzek(s, P):
    """Jediné viditelné patro pod horní hranou stěny: okna jsou tmavší úseky mezi světlejšími pilíři. Vrací zápis pro fasady3.dum, nebo None."""
    im, d = okna.load(s)
    a, ok, _ = okna.delight(im, d, s["n"])
    r = ok.mean(1)
    n = int(round(P / RES))
    if len(r) < n * .8:
        return None
    y0 = next((i for i in range(min(len(r) - 1, n)) if r[i] > .6), None)
    if y0 is None or r[y0:y0 + int(2. / RES)].mean() < .7:
        return None
    y1 = min(y0 + int(2.7 / RES), len(r))
    while y1 > y0 and r[y1 - 1] < .5:
        y1 -= 1
    if (y1 - y0) * RES < 1.7:
        return None
    L, k = (a @ LW)[y0:y1], ok[y0:y1]
    L = np.where(k, L, np.nan)
    W = L.shape[1]
    m = int(1.6 / RES)
    zed = np.array([np.nanpercentile(L[:, max(0, x - m):x + m + 1], 82) for x in range(W)])
    tma = np.where(k, L < .6 * zed[None], False)
    pas = tma[int(.25 / RES):int(2.2 / RES)]
    c = cv2.blur(pas.mean(0).astype(np.float32)[None], (3, 1))[0]
    out = []
    for x0, x1 in F.useky(c > .3, int(.18 / RES)):
        if (x1 - x0) * RES < .5 or c[x0:x1].mean() < .36:
            continue
        q = np.flatnonzero(tma[:, x0:x1].mean(1) > .42)
        if not len(q) or (q[-1] - q[0]) * RES < .6:
            continue
        kus = max(1, int(round((x1 - x0) * RES / 2.1))) if (x1 - x0) * RES > 3.4 else 1
        e = np.linspace(x0 * RES, x1 * RES, kus + 1)
        out += [dict(druh="okno", x0=u + (.05 if kus > 1 else 0), x1=v - (.05 if kus > 1 else 0), y0=(y0 + q[0]) * RES, y1=(y0 + q[-1] + 1) * RES, sk=.6) for u, v in zip(e[:-1], e[1:])]
    if not out or sum(o["x1"] - o["x0"] for o in out) > .85 * W * RES:
        return None
    return dict(typ=None, r=fasady3.usporadej(out, [], n, W, P), zrc=False, pos=0, W0=W, W=W, n=n, P=P, K=1, sila=1, ncc=1.)


def kryje(s, P_):
    """Stojí před stěnou předsazený pás? Pak je z ní vidět jen patro nad ním. P_ = pásy domu z pasy.pkl."""
    n = np.array([s["n"][0], -s["n"][1]])
    q = s["tri"].reshape(-1, 3)
    u, d = (q[:, 0] - O[0]) * -n[1] + (O[1] - q[:, 1]) * n[0], float(np.mean((q[:, 0] - O[0]) * n[0] + (O[1] - q[:, 1]) * n[1]))
    a, c = u.min(), u.max()
    return sum(max(0., min(c, p["c"]) - max(a, p["a"])) for p in P_ if n @ p["n"] > .998 and -.4 < p["D"] - d < 6.5) > .5 * (c - a)


def vyskyt(s, q, jiste=False):
    """U každého okna a lodžie v kterých patrech je na snímku opravdu vidět: přízemí s obchody nebo podloubím se od pater nad ním liší.
    Patro, které vidět není, okno dostane. Zapisuje masku pater "patra". jiste = lodžie předsazeného průčelí už potvrdila hloubka."""
    im, d = okna.load(s)
    a, ok, _ = okna.delight(im, d, s["n"])
    g = np.log(np.maximum(a @ LW, .02)).astype(np.float32)
    dat = d > -2.4
    P, n = q["P"], int(round(q["P"] / RES))
    if not q["nk"]:
        return dict(q, okna=[], lod=[])
    for o in [*q["okna"], *q["lod"]]:
        x0, x1 = max(0, int((o["x0"] - .4) / RES)), int((o["x1"] + .4) / RES)
        K, vid = [], []
        for k in range(q["nk"]):
            y = int(round((q["yp"] + (k - 1) * P) / RES))
            r = np.clip(np.arange(y, y + n), 0, g.shape[0] - 1)
            uvnitr = (np.arange(y, y + n) >= 0) & (np.arange(y, y + n) < g.shape[0])
            v = dat[r, x0:x1] & uvnitr[:, None]
            vid.append(float(v.mean()) if v.size else 0.)
            K.append(np.where(v, g[r, x0:x1], np.nan) if v.size else np.full((n, 1), np.nan))
        videt = [k for k in range(q["nk"]) if vid[k] > .45]
        m = (1 << q["nk"]) - 1
        K = np.stack(K)
        if videt:                                        # hladká zeď, stín nebo koruna stromu není okno
            z = np.nanmedian(K[videt], 0)
            o["ruch"] = float(np.nanstd(z)) if np.isfinite(z).any() else 0.
            e = max(1, int(.5 / RES))                    # okno i zábradlí lodžie se střídají se zdí svisle, stín na štítu ne
            o["pruhy"] = float(np.nanstd(np.nanmean(z[:, e:-e] if z.shape[1] > 3 * e else z, 1)))
        if len(videt) >= 3:
            for k in range(q["nk"] - 1, -1, -1):         # odspodu: lodžie se od sebe liší věcmi na nich, takže u nich končí první shodou
                if k not in videt:
                    if "lo" in o:                        # pod zakrytým patrem se už nedá poznat, kde lodžie končí
                        break
                    continue
                z = np.nanmedian(K[[j for j in videt if j != k]], 0)
                w = np.isfinite(z) & np.isfinite(K[k])
                if w.sum() > 60:
                    x, y = K[k][w] - K[k][w].mean(), z[w] - z[w].mean()
                    if (x * y).sum() < .22 * np.sqrt((x * x).sum() * (y * y).sum()):
                        m &= ~(1 << k)
                    elif "lo" in o:
                        break
        if "lo" not in o and m:                          # jedno vynechané patro mezi okny je záclona nebo stín, ne slepá zeď
            on = [k for k in range(q["nk"]) if m >> k & 1]
            for a_, b_ in zip(on[:-1], on[1:]):
                if b_ - a_ < 4:
                    m |= ((1 << b_) - 1) & ~((1 << a_) - 1)
        if "lo" in o:                                    # lodžie: výklenek je hluboko pod rovinou zdi, nebo tak hluboko, že na snímku chybí
            y0, y1 = max(0, int((q["yp"] - 2.4) / RES)), int((q["yp"] + (q["nk"] - 1) * P) / RES)
            k = d[y0:y1, int((o["x0"] + .2) / RES):int((o["x1"] - .2) / RES)]
            r = (k > -2.4).any(1) if k.size else np.zeros(1, bool)
            o["hloubka"] = float((k[r] < -.3).mean()) if r.any() else 0.
        if jiste and "lo" in o and bin(m).count("1") < q["nk"] - 2:
            m = (1 << q["nk"]) - 1                       # z průčelí nezmizí víc než přízemí a jedno patro
        o["patra"] = m
        o["je"] = sum(m >> k & 1 for k in videt) / max(len(videt), 1)
    for d_ in ("okna", "lod"):
        q[d_] = [o for o in q[d_] if o.get("ruch", 1.) > .16 and (o["hloubka"] > .16 if d_ == "lod" else o.get("pruhy", 1.) > .09) and o["je"] > .45 or d_ == "lod" and jiste]
    return q


def okenni(v, sir):
    """Podíl oken a lodžií v rozvržení, dokud ještě není rozepsané po patrech."""
    _, _, _, O, L = v["r"]
    return sum((o["x1"] - o["x0"]) * o["h"] for o in O) / (sir * v["P"]) + .5 * sum(q[1] - q[0] for q in L) / sir


def dum(a):
    """Prázdné stěny jednoho domu: popisy pro společné typy a zápisy z jediného patra."""
    b, stare, P0, P_ = a
    f = DATA + "fas/%d.pkl" % b
    if b in fasady4.NECTI or not os.path.exists(f):
        return b, [], {}, {}
    with open(f, "rb") as q:
        S = pickle.load(q)["walls"]
    L, V, S_ = [], {}, {}
    for i, s in enumerate(S):
        sir, vys = s["u1"] - s["u0"], s["z1"] - s["z0"]
        if s.get("zadni") or (b, i) in NE or sir < 2.2 or vys < 2.3 or s["area"] < 10 or i in stare and fasady4.podil(stare[i]) > .08:
            continue
        s, m = srovnej(s)
        im, d = okna.load(s)
        vis = float(((d > -2.2) & (d < .55)).mean())
        P = P0 or 2.8
        if vis >= .22 and s["area"] >= 20 and vys > 1.7 * P and not (P_ and kryje(s, P_)):
            q = fasady1.popis(b, i, s, P, vis)
            if q:
                L.append(q)
                S_[i] = (sir, vis, m)
                continue
        q = prouzek(s, P)
        if q:
            V[i] = q
    return b, L, V, S_


def rucni(b, i, r):
    """Průčelí odečtené okem (fasady_rucne.py) ve tvaru, jaký dává čtení ze snímku: [(číslo dílu, zápis)].
    V jednom místě podél stěny unese panel jen jedno okno nebo lodžii, proto se stěna s jinými okny v přízemí rozřeže na vodorovné díly."""
    P, out = r["P"], []
    rezy = (0., *r.get("rezy", ()), 1e3)
    for m, (od, do) in enumerate(zip(rezy[:-1], rezy[1:])):
        v = dict(typ=(b, i), r=(r["yp"] % P, None, 1.5, [dict(x0=0, x1=1, r=0., h=1.5)], []), zrc=False, pos=0, W0=1, W=1, n=1, P=P, K=9, sila=99, ncc=1.)
        q = fasady3.dum((b, {i: v}))[1][i]
        posun = int(round((r["yp"] - q["yp"]) / P))      # patro 0 v tabulce je tolikáté patro panelu
        if max((o[3] for o in r["okna"]), default=0) > q["yp"] + (q["nk"] - 1) * P + .02:      # podlaha přízemí leží pod snímkem stěny
            q["nk"] += 1
            q["pole"], q["vaha"] = (np.concatenate([a, a[-2:]]) for a in (q["pole"], q["vaha"]))
        q.update(okna=[], lod=[], od=od, rucni=1, barvy=r.get("barvy"))
        for a, c, t, u in r["okna"]:
            k = max(0, int(np.ceil((u - .02 - q["yp"]) / P)))
            if od <= (t + u) / 2 < do and k < q["nk"]:
                r_, h = q["par"] - (q["yp"] + k * P - u), u - t
                o = next((o for o in q["okna"] if abs(o["x0"] - a) + abs(o["x1"] - c) + abs(o["r"] - r_) + abs(o["h"] - h) < .12), None)
                if o:                                    # stejné okno v dalším patře je tentýž sloupec
                    o["patra"] |= 1 << k
                else:
                    q["okna"].append(dict(x0=a, x1=c, r=r_, h=h, m=[9.] * q["nk"], vid=[1.] * q["nk"], patra=1 << k))
        for a, c, k0, k1, *bal in r.get("lod", ()):      # pátá položka = barva zábradlí balkonu, který stojí před zdí; slovník = vlastnosti lodžie
            K = [k + posun for k in range(k0, k1 + 1) if od <= r["yp"] + k * P - 1.2 < do and k + posun < q["nk"]]
            if K:
                vl = bal[0] if bal and isinstance(bal[0], dict) else dict(zab=np.array(bal[0]), hi=.9) if bal else {}
                q["lod"].append({**dict(x0=a, x1=c, lo=-1.4, hi=.1, vid=[1.] * q["nk"], zab=None, prvni=k0 + posun, patra=sum(1 << k for k in K)), **vl})
        out.append((m, q))
    return out


def rucne(R):
    """Zapíše do výsledku všechna průčelí z tabulky; u pásů najde číslo podle domu a šířky."""
    pasu = vystup("pasy.pkl") if os.path.exists(OUT + "pasy.pkl") else []
    n = 0
    for k, r in T.RUCNI.items():
        b, i = k[0], k[1]
        if i == "pás":
            j = min((j for j, q in enumerate(pasu) if q["dum"] == b and (q.get("jm") == k[2] or not isinstance(k[2], str))),
                    key=lambda j: isinstance(k[2], str) or abs(pasu[j]["c"] - pasu[j]["a"] - k[2]), default=None)
            if j is None:
                continue
            b, i = PRVNI + j, None
        with open(DATA + "fas/%d.pkl" % b, "rb") as f:
            S = pickle.load(f)["walls"]
        if i is None:
            i = max((j for j in range(len(S)) if not S[j].get("zadni")), key=lambda j: S[j]["area"])
        for m, q in rucni(b, i, r):
            R[b, DIL * m + i] = dict(q, treti=1)
        n += 1
    return n


def jen_barvy(R):
    """Barvy zapsané v tabulce u stěn, jejichž okna přečetl snímek."""
    pasu = vystup("pasy.pkl") if os.path.exists(OUT + "pasy.pkl") else []
    n = 0
    for (b, i), q in R.items():
        if q.get("rucni"):
            continue
        c = T.BARVY.get((b, i))
        d = b
        if b >= PRVNI:
            p = pasu[b - PRVNI]
            d, s = p["dum"], p["p"].centroid
            for (dum_, x, z), bar in T.PASY_BARVY.items():
                if dum_ == d and np.hypot(s.x - x, s.y - z) < 5:
                    c = [(0, 99, -9, 99, bar)]
        if d in T.VILADOMY:
            with open(DATA + "fas/%d.pkl" % b, "rb") as f:
                y = pickle.load(f)["walls"][i]["z1"] - 300 - T.USTOUPENE
            c = [(0, 99, -9, 99 if b >= PRVNI else y, T.KREMOVA)] + ([(0, 99, y, 99, T.PISKOVA)] if b < PRVNI else [])
        if c:
            q["barvy"] = c
            n += 1
    return n


def rozepis(a):
    """Rozvržení po patrech (fasady3.dum) a z něj jen to, co je na snímku vidět."""
    b, V = a
    with open(DATA + "fas/%d.pkl" % b, "rb") as q:
        S = pickle.load(q)["walls"]
    posunute = {i: srovnej(S[i])[0] for i in V}
    b, R = fasady3.dum((b, V))
    return b, {i: vyskyt(posunute[i], q, b >= PRVNI) for i, q in R.items()}


def oprav(a):
    """Stěny jednoho domu z prvních dvou čtení: kde lodžie nemá hloubku nebo okna nesedí na snímek, vybere se lepší čtení."""
    b, D, P0, J = a
    with open(DATA + "fas/%d.pkl" % b, "rb") as f:
        S = pickle.load(f)["walls"]
    o = {}
    for i, q in D.items():
        if q["sir"] * q["vys"] > 45 and (q["okna"] or q["lod"] or i in J):
            n, h0, h1 = lepsi(b, i, srovnej(S[i])[0], q, P0, vyskyt, J.get(i))
            if n is not q:
                o[i] = n
    return b, o


def main():
    t0 = time.time()
    if not os.path.exists(OUT + "fasady3_druhe.pkl"):
        shutil.copy(OUT + "fasady3.pkl", OUT + "fasady3_druhe.pkl")
    R = vystup("fasady3_druhe.pkl")
    D = defaultdict(dict)
    for (b, i), v in R.items():
        D[b][i] = v
    patro = {}
    for b, q in D.items():
        w = sorted((r["P"], fasady4.podil(r) * r["sir"] * r["vys"]) for r in q.values() if fasady4.podil(r) > .12)
        if w:
            c = np.cumsum([x[1] for x in w])
            patro[b] = float(w[int(np.searchsorted(c, c[-1] / 2))][0])
    pasu = defaultdict(list)
    for q in vystup("pasy.pkl") if os.path.exists(OUT + "pasy.pkl") else []:
        pasu[q["dum"]].append(q)
    rodic = {PRVNI + i: q["dum"] for i, q in enumerate(vystup("pasy.pkl"))} if os.path.exists(OUT + "pasy.pkl") else {}
    domy = {w["b"] for w in vystup("budovy.pkl")["info"] if w["A"] and w["b"] < PRVNI} | set(D) | set(rodic)
    if sys.argv[1:]:
        domy = set(map(int, sys.argv[1:]))
    L, V = [], defaultdict(dict)
    with Pool(2) as p:
        for b, l, v, _ in p.imap_unordered(dum, [(b, D.get(b, {}), patro.get(rodic.get(b, b)), pasu.get(b)) for b in sorted(domy)], chunksize=4):
            L += l
            V[b].update(v)
        jeden = sum(len(v) for v in V.values())
        for K in ([q for q in L if q["b"] < PRVNI], [q for q in L if q["b"] >= PRVNI]):      # typy předsazených průčelí zvlášť
            for (b, i), v in (fasady3.typy(K, fasady1.spoj(K)) if K else {}).items():
                if okenni(v, v["W"] * RES) > .07:
                    V[b][i] = v
        n = pl = 0
        for b, o in p.imap_unordered(rozepis, [(b, v) for b, v in V.items() if v], chunksize=4):
            for i, q in o.items():
                if not q["okna"] and not q["lod"]:
                    continue
                q["treti"] = 1
                R[b, i] = q
                n += 1
                pl += q["sir"] * q["vys"]
    with Pool(2) as p:
        stare, jine = defaultdict(dict), defaultdict(dict)
        for (b, i), q in (vystup("fasady3_jine.pkl") if os.path.exists(OUT + "fasady3_jine.pkl") else {}).items():
            jine[b][i] = q
        for (b, i), q in R.items():
            if not q.get("treti") and (not sys.argv[1:] or b in domy):
                stare[b][i] = q
        opr = 0
        for b, o in p.imap_unordered(oprav, [(b, v, patro.get(b), jine[b]) for b, v in stare.items()], chunksize=4):
            for i, q in o.items():
                R[b, i] = q
                opr += q["sir"] * q["vys"]
    print("lepší čtení proti průměru typu", sum(1 for q in R.values() if q.get("opravene")), "stěn %.0f m2" % opr, "%.0f s" % (time.time() - t0))
    if not sys.argv[1:]:
        print("odečtených okem", rucne(R), "jen barvy", jen_barvy(R))
    print("prázdných stěn", len(L), "+ jediné patro", jeden, "→ doplněných", n, "%.0f m2" % pl, "%.0f s" % (time.time() - t0))
    uloz("fasady3_zkouska.pkl" if sys.argv[1:] else "fasady3.pkl", R)


if __name__ == "__main__":
    sys.exit(main())
