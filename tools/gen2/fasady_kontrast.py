"""Čtení průčelí podle kontrastu: tmavé obdélníky ve světlé zdi, zarovnané do sloupců a pater.

Tři předchozí čtení hledají panelovou soustavu (moduly, opakování pater na celé stěně). Novostavba s bílou omítkou, černými okny a skleněným zábradlím
má na snímku okna jako vystřižená, a přesto zůstala slepá. Tady stačí odlišit okno od zdi podle místního jasu a ověřit, že obdélníky leží nad sebou.
Světlejší spodek otvoru je zábradlí: lodžie nebo francouzské okno. Díra ve snímku uprostřed zdi je hluboká řada lodžií, kam rovina stěny nedosáhla.
Výsledek má tvar ručního zápisu (fasady_rucne.py), takže ho kreslí tatáž cesta. Vyhraje jen tam, kde sedí na snímek zřetelně lépe než dosavadní čtení.

python3 fasady_kontrast.py            všechny domy se snímky stěn → fasady3.pkl
python3 fasady_kontrast.py dům …      náhled do /tmp/kontrast.jpg
"""
import math
import os
import pickle
import sys
import time
from collections import defaultdict
from multiprocessing import Pool

import cv2
import numpy as np

sys.path.insert(0, "/home/claude/barrandov/gen")
import okna  # noqa: E402
from fasada import LW, RES, useky  # noqa: E402
from barvy import SLUNCE  # noqa: E402
from spolecne import DATA, uloz, vystup  # noqa: E402

TMA = .52                                                # okno je aspoň o polovinu tmavší než zeď kolem
HLAVA = 2.4                                              # nadpraží nad podlahou
LEPSI, LEPSI_NOVE, ASPON = .25, .18, .30                 # o kolik musí být shoda se snímkem lepší (sídliště, novostavba) a jaká aspoň


def obdelniky(im, d):
    """Tmavé obdélníky ve zdi: [x0, x1, y0, y1, hloubka, jas spodku proti vršku] v metrech, maska platných bodů a jas."""
    ok = d > -2.5
    L = okna.lin(im) @ LW
    zed = okna.pct(L, ok, 3.2 / RES)
    ok_ = cv2.erode(ok.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    tma = (ok_ & (L < TMA * zed)).astype(np.uint8)
    tma = cv2.morphologyEx(cv2.morphologyEx(tma, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))      # svod mezi okny je užší než 0,4 m
    n, lab, st, _ = cv2.connectedComponentsWithStats(tma, connectivity=4)
    o = []
    for k in range(1, n):
        x, y, w, h, a = st[k]
        if .42 < w * RES < 5.2 and .5 < h * RES < 3.2 and a > .55 * w * h:
            m = lab[y:y + h, x:x + w] == k
            q, r = L[y:y + h, x:x + w], int(h * .58)
            o.append((x * RES, (x + w) * RES, y * RES, (y + h) * RES, float(np.median(d[y:y + h, x:x + w][m])), float(np.median(q[r:-1] if h - r > 3 else q) / max(np.median(q[1:r]), 1e-3))))
    return np.array(o).reshape(-1, 6), ok, L


def patro(s):
    """Stěna o jediném patře (ustoupené patro, přístavek): aspoň dvě okna se stejnou horní hranou. Zatažené bílé rolety mezi nimi jsou také okna."""
    im, d = okna.load(s)
    o, ok, L = obdelniky(im, d)
    vys, sir = ok.shape[0] * RES, ok.shape[1] * RES
    o = o[(o[:, 3] - o[:, 2] > .7) & (o[:, 1] - o[:, 0] < 4.6) & (o[:, 3] < vys + .1)] if len(o) else o
    if len(o) < 2 or ok.mean() < .75 or vys < 2.4:
        return None
    n = np.abs(o[:, None, 2] - o[None, :, 2]) < .35
    r = o[n[np.argmax((n * (o[:, 1] - o[:, 0])).sum(1))]]
    t, u = float(np.median(r[:, 2])), float(np.median(r[:, 3]))
    if len(r) < 2 or not .8 < u - t < 3. or (r[:, 1] - r[:, 0]).sum() < max(1.2, .07 * sir) or not .25 < t < .6 * vys or vys - u < .5 and u - t < 1.7:
        return None                                      # tmavý pruh u země nebo pod střechou není řada oken
    sv = cv2.morphologyEx((ok & (L > 1.7 * okna.med(L, ok))).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m, _, st, _ = cv2.connectedComponentsWithStats(sv, connectivity=4)
    B = [(x * RES, (x + w) * RES) for x, y, w, h, a in st[1:] if .5 < w * RES < 3.2 and abs(y * RES - t) < .4 and abs((y + h) * RES - u) < .5 and a > .75 * w * h]
    X = sorted([(q[0], q[1]) for q in r] + [b for b in B if all(b[1] < q[0] + .1 or b[0] > q[1] - .1 for q in r)])
    P = max(2.8, min(vys, 3.4))
    yp = min(max(t + HLAVA, u + .05), vys + .3)
    return dict(P=round(P, 2), yp=round(yp, 2), okna=[(round(a, 2), round(b, 2), round(t, 2), round(u, 2)) for a, b in X], lod=[], barvy=None, zed=np.full(3, .6), ram=0)


def sloupce(o, mez=.45):
    """Obdélníky nad sebou: seskupené podle obou svislých hran."""
    sk = []
    for i in np.argsort(o[:, 0]):
        for s in sk:
            q = o[s]
            if abs(np.median(q[:, 0]) - o[i, 0]) < mez and abs(np.median(q[:, 1]) - o[i, 1]) < mez:
                s.append(i)
                break
        else:
            sk.append([i])
    return sk


def perioda(o, sk):
    """Výška patra z rozestupů obdélníků ve sloupcích."""
    r = []
    for s in sk:
        c = np.sort(o[s, 2])
        r += [v for v in np.diff(c) if 2.5 < v < 4.2]
    if len(r) < 4:
        return None
    h, k = np.histogram(r, np.arange(2.5, 4.25, .1))
    m = k[int(np.argmax(np.convolve(h, [1, 1, 1], "same")))] + .05
    r = [v for v in r if abs(v - m) < .16]
    return float(np.mean(r)) if len(r) >= 4 else None


def diry(ok, P, yp, n):
    """Pole, kde snímek ve všech patrech skoro nic nemá, ačkoli zeď kolem ano: hluboké lodžie (x0, x1, první a poslední patro)."""
    H, W = ok.shape
    k_, U = int(1. / RES), []
    for k in range(n):
        a, b = max(0, int((yp + k * P - 2.7) / RES)), min(H, int((yp + k * P) / RES))
        if b - a < 1.6 / RES:
            continue
        m = cv2.blur((ok[a:b].mean(0) < .62).astype(np.float32)[None], (2 * k_ + 1, 1)) > .5
        m = cv2.morphologyEx(np.pad(m.astype(np.uint8), ((0, 0), (2 * k_, 2 * k_))), cv2.MORPH_CLOSE, np.ones((1, 2 * k_ + 1), np.uint8))[0, 2 * k_:-2 * k_] > 0
        U += [(x0 * RES, x1 * RES, k) for x0, x1 in useky(m) if (x1 - x0) * RES > 4.5 and x0 > 1.5 / RES and x1 < W - 1.5 / RES]
    o = []
    for x0, x1, k in U:                                  # stejné pole v sousedních patrech
        for q in o:
            if q[3] == k - 1 and min(x1, q[1]) - max(x0, q[0]) > .75 * (max(x1, q[1]) - min(x0, q[0])):
                q[0], q[1], q[3] = min(x0, q[0]), max(x1, q[1]), k
                break
        else:
            o.append([x0, x1, k, k])
    return [q for q in o if q[3] > q[2]]


def balkony(L, ok, P, yp, K, sloupy):
    """Svislé pásy balkonů a lodžií mimo okna: (x0, x1). Místo zdi je v nich ve všech patrech něco jiného (zábradlí, stín, sklo) a patra se podobají."""
    zed = np.maximum(okna.pct(L, ok, 3.2 / RES), 1e-3)
    H, W = ok.shape
    jine = ~ok | (L < .78 * zed) | (L > 1.5 * zed)
    f = np.log(np.maximum(np.where(ok, L, .02) / zed, .03)).astype(np.float32)
    n = int(round(P / RES))
    R = [np.arange(a, a + n) for a in (int(round((yp + (k - 1) * P) / RES)) for k in K) if a >= 0 and a + n <= H]
    if len(R) < 3:
        return []
    m = np.mean([cv2.blur(jine[r[int(.35 * n):]].mean(0).astype(np.float32)[None], (5, 1))[0] > .62 for r in R], 0) > .6
    for x0, x1 in sloupy:
        m[max(0, int((x0 - .25) / RES)):int((x1 + .25) / RES)] = False
    o = []
    for a, b in useky(m):
        if (b - a) * RES < 1.7:
            continue
        q = np.array([f[r, a:b].mean(1) for r in R])
        q = (q - q.mean(1, keepdims=True)) / np.maximum(q.std(1, keepdims=True), 1e-3)
        c = np.median([(q[i] * q[j]).mean() for i in range(len(q)) for j in range(i)])
        if c > .45:
            o.append((a * RES, b * RES))
    return o


def cti(s, drive=None):
    """Zápis průčelí jedné stěny, nebo None, když okna nejsou jasně vidět. drive = dosavadní čtení: jeho souvislé pole lodžií přes děravý snímek zůstane."""
    im, d = okna.load(s)
    o, ok, L = obdelniky(im, d)
    if len(o) < 6:
        return None
    sk = [q for q in sloupce(o) if len(q) >= 2]
    P = perioda(o, sk)
    if P is None or sum(len(q) >= 3 for q in sk) < 1 or sum(len(q) for q in sk) < 6:
        return None
    v = np.concatenate([o[q] for q in sk])
    if (v[:, 3] - v[:, 2] > 1.1).sum() >= 6:             # drobné kusy (pruhy v díře mezi lodžiemi) o podlaze nevypovídají
        v = v[v[:, 3] - v[:, 2] > 1.1]
    f = np.angle(np.exp(2j * np.pi * (v[:, 2] + HLAVA) / P).mean()) / (2 * np.pi) * P       # společná fáze podlah
    yp = f % P
    if yp < 1.6:
        yp += P                                          # první podlaha leží pod prvním celým patrem
    zlom = np.abs((v[:, 2] + HLAVA - f + P / 2) % P - P / 2)
    if np.median(zlom) > .45:
        return None
    H, W = ok.shape
    ok_, lod_ = [], []
    # podlaha neleží nad spodkem otvorů: francouzské okno jinak přesahuje do patra pod sebou a kreslí se o patro níž
    e = [np.median(o[q][:, 3] - np.round((o[q][:, 2] + HLAVA - yp) / P) * P) - yp for q in sk if len(q) >= 3 and np.median(o[q][:, 3] - o[q][:, 2]) > 1.1]
    yp += float(np.clip(max(e, default=0.) + .02, 0, .7))
    n = int((H * RES - yp) / P + 1.6)
    pata = max(yp + P * round((v[:, 2].max() + HLAVA - yp) / P), 0)          # podlaha nejnižšího čteného patra
    nej = int(round((pata - yp) / P))
    U = sorted((q["x0"], q["x1"]) for q in (drive or {}).get("lod", ()))
    G = []
    for x0, x1 in U:                                     # sousední lodžie jako jedno pole
        if G and x0 - G[-1][1] < .8:
            G[-1][1] = x1
        else:
            G.append([x0, x1])
    G = [(x0, x1, int(round((v[:, 2].min() + HLAVA - yp) / P)), nej) for x0, x1 in G if x1 - x0 > 8 and ok[int(max(yp - P, 0) / RES):int(pata / RES), int(x0 / RES):int(x1 / RES)].mean() < .75]
    D = [(a, b, k, min(c, nej)) for a, b, k, c in diry(ok, P, yp, n) + G if min(c, nej) > k]
    for x0, x1, k0, k1 in D:
        m = max(1, int(round((x1 - x0) / 4.6)))
        lod_ += [(round(x0 + (x1 - x0) * j / m + .12, 2), round(x0 + (x1 - x0) * (j + 1) / m - .12, 2), k0, k1) for j in range(m)]
    for q in sk:
        a = o[q]
        x0, x1 = np.median(a[:, 0]), np.median(a[:, 1])
        if any(b0 - .3 < (x0 + x1) / 2 < b1 + .3 for b0, b1, *_ in D):
            continue
        k = np.round((a[:, 2] + HLAVA - yp) / P).astype(int)
        t, u = np.median(a[:, 2] - k * P), np.median(a[:, 3] - k * P)
        t = max(t, yp - P + .12)
        K = set(int(j) for j in k if 0 <= j < n)
        for j in range(min(K, default=0), max(K, default=0)):
            K.add(j)                                     # vynechané patro mezi okny je záclona nebo odraz
        for j in range(n):
            y0, y1 = int((t + j * P) / RES), int((u + j * P) / RES)
            if j not in K and 0 <= y0 and y1 < H and j + 1 in K and ok[y0:y1, int(x0 / RES):int(x1 / RES)].mean() < .35:
                K.add(j)
        if len(K) < 2:
            continue
        if x1 - x0 > 1.8 and u - t > 1.5 and (np.median(a[:, 4]) < -.45 or np.median(a[:, 5]) > 1.35 and u - t > 1.9):      # výklenek nebo skleněné zábradlí
            K = sorted(K)
            for j in np.split(K, np.flatnonzero(np.diff(K) > 1) + 1):
                lod_.append((round(float(x0), 2), round(float(x1), 2), int(j[0]), int(j[-1])))
        else:
            ok_ += [(round(float(x0), 2), round(float(x1), 2), round(float(t + j * P), 2), round(float(u + j * P), 2)) for j in sorted(K)]
    if len(ok_) + sum(q[3] - q[2] + 1 for q in lod_) < 6:
        return None
    vsude = sorted({int(round((q[2] + HLAVA - yp) / P)) for q in ok_} | {k for q in lod_ for k in range(q[2], q[3] + 1)})
    for x0, x1 in balkony(L, ok, P, yp, vsude, [q[:2] for q in ok_ + lod_]):
        m = max(1, int(round((x1 - x0) / 5.)))
        lod_ += [(round(x0 + (x1 - x0) * j / m + .06, 2), round(x0 + (x1 - x0) * (j + 1) / m - .06, 2), vsude[0], vsude[-1]) for j in range(m)]
    a = okna.delight(im, d, s["n"])[0]
    zed = np.percentile(a[:int(pata / RES)][ok[:int(pata / RES)]], 74, 0)
    r = [float((L[int(y0 / RES) + 3:int(y1 / RES) - 3, int(x0 / RES) + 3:int(x1 / RES) - 3] > .3 * np.percentile(L[ok], 80)).mean()) for x0, x1, y0, y1 in ok_ if y0 > 0 and x1 - x0 > .8 and y1 - y0 > .9]
    return dict(P=round(P, 3), yp=round(float(yp), 2), okna=ok_, lod=lod_, barvy=sokl(a, ok, pata), zed=zed, ram=2 if r and np.median(r) < .10 else 0)


def sokl(a, ok, pata):
    """Tmavý obklad přízemí pod posledním čteným patrem jako barevný pás, nebo None."""
    y = int((pata + .1) / RES)
    dole, nahore = ok[y:].copy(), ok[:y]
    if dole.sum() * RES * RES < 8 or not nahore.any():
        return None
    h, w = np.median(a[y:][dole], 0), np.percentile(a[:y][nahore], 70, 0)
    if h @ LW > .5 * (w @ LW):
        return None
    r = np.array([np.percentile(a[j][ok[j]] @ LW, 80) if ok[j].sum() > 8 else np.nan for j in range(max(0, y - int(1.2 / RES)), min(len(ok), y + int(1.6 / RES)))])
    j = next((j for j in range(len(r) - 6) if np.nanmax(np.append(r[j:j + 6], 0)) < .5 * (w @ LW) and np.isfinite(r[j])), int(1.2 / RES))
    return [(0, 99, round((max(0, y - int(1.2 / RES)) + j) * RES, 2), 99, tuple(round(float(c), 3) for c in np.maximum(h, .02)))]


def kryti(s, q):
    """Podíl průniku a sjednocení otvorů v zápise s tmavými místy stěny nad soklem."""
    im, d = okna.load(s)
    ok = d > -2.5
    L = okna.lin(im) @ LW
    T, M = ok & (L < TMA * okna.pct(L, ok, 3.2 / RES)), np.zeros(ok.shape, np.uint8)
    vsechna = 0
    for jm in ("okna", "lod"):
        for o in q[jm]:
            for k in range(q["nk"]):
                if o.get("patra", -1) >> k & 1:
                    y1 = q["yp"] + k * q["P"] - (q["par"] - o["r"] if jm == "okna" else 0.)
                    y0 = y1 - (o["h"] if jm == "okna" else 2.45)
                    M[max(0, int(y0 / RES)):max(0, int(y1 / RES)), max(0, int(o["x0"] / RES)):int(o["x1"] / RES)] = 1
                    vsechna = max(vsechna, y1)
    n = int((vsechna + .3) / RES)
    M, T, ok = M[:n] > 0, T[:n], ok[:n]
    return float((M & T).sum() / max(((M | T) & ok).sum(), 1))


def otvoru(q):
    """Kolik oken a lodžií má zápis přes všechna patra."""
    m = (1 << q["nk"]) - 1
    return sum(bin(o.get("patra", m) & m).count("1") for o in [*q["okna"], *q["lod"]])


def v_soklu(q, y):
    """Kolik otvorů zápisu leží na tmavém obkladu pod čarou y."""
    return sum(o.get("patra", -1) >> k & 1 for o in [*q["okna"], *q["lod"]] for k in range(q["nk"]) if q["yp"] + k * q["P"] - 1.3 > y)


def uplnost(q):
    """Jaká část pater je ve sloupcích otvorů obsazená (patra pod posledním čteným se nepočítají)."""
    m = [o.get("patra", 0) for o in [*q["okna"], *q["lod"]]]
    U = 0
    for v in m:
        U |= v
    return float(np.mean([bin(v).count("1") for v in m])) / max(bin(U).count("1"), 1) if m else 0.


def dum(a):
    """Stěny jednoho domu, na které čtení podle kontrastu sedí zřetelně lépe: {stěna: zápis}."""
    import fasady5
    from fasady_shoda import Snimek
    b, D = a
    with open(DATA + "fas/%d.pkl" % b, "rb") as f:
        S = pickle.load(f)["walls"]
    out = {}
    for i, s in enumerate(S):
        if s.get("zadni") or s["area"] < 20 or D.get(i, {}).get("rucni") and not D[i].get("kontrast"):
            continue
        s = fasady5.srovnej(s)[0]
        nizka = s["z1"] - s["z0"] < 5.8
        r = patro(s) if nizka else cti(s, D.get(i))
        if r is None or nizka and i in D and otvoru(D[i]):
            continue
        q = fasady5.rucni(b, i, r)[0][1]
        I, nove = Snimek(s), any(p.get("nove") for p in D.values())
        if I.dat.mean() < .35 and not r["lod"]:          # z vedlejší stěny je vidět jen proužek
            continue
        h1 = I.shoda(q) if not nizka else ASPON + .01       # na jediném patře se shoda měřit nedá, stačí stejná horní hrana oken
        h0 = I.shoda(D[i]) if i in D and otvoru(D[i]) else 0.
        if nove and h0 < .12 and I.dat.mean() < .6 and r["lod"]:         # skoro celá stěna je díra: obě shody jsou náhoda, platí pole hlubokých lodžií
            h0, h1 = 0., max(h1, ASPON + .01)
        if nove and h0 and (kryti(s, q) > kryti(s, D[i]) + .1 or r["barvy"] and v_soklu(D[i], r["barvy"][0][2]) > .1 * otvoru(D[i])):      # u novostavby s čistým kontrastem rozhoduje překryv, lodžie shodu kazí
            h1 = max(h1, h0 + LEPSI_NOVE + .01)
        # panelák s bledými závěsy v oknech čte kontrast jen zčásti: i při lepší shodě nesmí otvorů ubýt a sloupce musí být úplné
        if h1 > (ASPON if not h0 else max(ASPON, h0 + (LEPSI_NOVE if nove else LEPSI))) and (not h0 or otvoru(q) > (.5 if nove else .8) * otvoru(D[i])) and uplnost(q) > (.7 if nove or not h0 else .9):
            sl = math.cos(math.atan2(s["n"][0], s["n"][1]) - math.radians(SLUNCE)) > .15
            out[i] = dict(q, treti=1, kontrast=1, ram=r["ram"], zed=(sl, r["zed"]), shoda=(round(float(h0), 2), round(float(h1), 2)), **({"nove": 1} if nove else {}))
    return b, out


def bez_kontrastu(F):
    """Čtení před tímto krokem: nahrazená průčelí se vrátí, doplněná zmizí. Krok jde díky tomu pustit znovu se stejným výsledkem."""
    F = {k: r["puvodni"] if r.get("kontrast") else r for k, r in F.items()}
    return {k: r for k, r in F.items() if r is not None}


def srovnej_sokly(D):
    """Obklad přízemí má jeden dům jeden: odstín z mediánu jeho stěn, bez modrého nádechu stínu."""
    c = np.median([q["barvy"][0][4] for q in D], 0)
    c = np.minimum(.45 * c + .55 * (c @ LW), .16)
    for q in D:
        q["barvy"] = [(*q["barvy"][0][:4], tuple(round(float(v), 3) for v in c))]


def svetla_omitka(o):
    """Bílá nebo skoro bílá omítka novostavby podle osluněných stěn; None u barevného domu a u sídliště."""
    if not o or not all(q.get("nove") for q in o.values()) or len(o) < 2:
        return None
    Z = [q["zed"][1] for q in o.values() if q["zed"][0]] or [q["zed"][1] for q in o.values()]
    c = np.median(Z, 0)
    if c @ LW < .46 or c.max() - c.min() > .16:
        return None
    c = .5 * c + .5 * (c @ LW)
    return tuple(round(float(v), 3) for v in np.minimum(c * max(1., .68 / c.max()), .74))


def jednotny_dum(b, o, D, c):
    """Všechny přečtené stěny světlého domu dostanou stejnou omítku, rámy a tmavý obklad přízemí ve stejné výšce."""
    with open(DATA + "fas/%d.pkl" % b, "rb") as f:
        z1 = [s["z1"] for s in pickle.load(f)["walls"]]
    vaha = [(q["sir"] * q["vys"], q["ram"]) for q in o.values()]
    ram = 2 if sum(p for p, r in vaha if r) > .4 * sum(p for p, _ in vaha) else 0
    s = [(z1[i] - q["barvy"][0][2], q["barvy"][0][4]) for i, q in o.items() if q.get("barvy")]
    o.update({i: dict(r, kontrast=1, puvodni=r) for i, r in D.items() if i not in o and i < 10000 and (r["okna"] or r["lod"]) and r.get("barvy") is None})
    for i, q in o.items():
        y = z1[i] - float(np.median([v[0] for v in s])) if s else 1e3
        q["barvy"] = [(0, 99, -9, 99, c)] + ([(0, 99, round(y, 2), 99, s[0][1])] if 3 < y < q["vys"] - .8 else [])
        q["ram"] = ram


def main():
    t0 = time.time()
    F = bez_kontrastu(vystup("fasady3.pkl"))
    D = defaultdict(dict)
    for (b, i), r in F.items():
        if i < 10000:
            D[b][i] = r
        else:
            D[b][i % 10000] = dict(r, rucni=1)
    ids = sorted(int(f[:-4]) for f in os.listdir(DATA + "fas") if int(f[:-4]) in D)
    n, pl, no = 0, 0., 0
    with Pool(2) as p:
        for b, o in p.imap_unordered(dum, [(b, D[b]) for b in ids], chunksize=6):
            if s := [q for q in o.values() if q.get("barvy")]:
                srovnej_sokly(s)
            c = svetla_omitka(o)
            if c is not None:                            # světlý dům má všechny stěny ze stejné omítky, i ty přečtené dřív
                jednotny_dum(b, o, D[b], c)
            for i, q in o.items():
                no += not (i in D[b] and (D[b][i]["okna"] or D[b][i]["lod"]))
                F[b, i] = dict(q, puvodni=F.get((b, i)))
                n += 1
                pl += q["sir"] * q["vys"]
    uloz("fasady3.pkl", F)
    print("stěn podle kontrastu", n, "z toho dosud prázdných", no, "%.0f m2" % pl, "domů", len({b for (b, _), q in F.items() if q.get("kontrast")}), "%.0f s" % (time.time() - t0))


def nahled(ids):
    R = []
    for b in ids:
        with open(DATA + "fas/%d.pkl" % b, "rb") as f:
            S = pickle.load(f)["walls"]
        for i, s in enumerate(S):
            if s["area"] < 60 or s["z1"] - s["z0"] < 7:
                continue
            im, d = okna.load(s)
            r = cti(s)
            a = np.ascontiguousarray(cv2.convertScaleAbs(im[:, :, ::-1], alpha=1.5, beta=12))
            f = 290 / a.shape[0]
            a = cv2.resize(a, None, fx=f, fy=f)
            g = f / RES
            if r:
                for x0, x1, y0, y1 in r["okna"]:
                    cv2.rectangle(a, (int(x0 * g), int(y0 * g)), (int(x1 * g), int(y1 * g)), (0, 0, 255), 1)
                for x0, x1, k0, k1 in r["lod"]:
                    for k in range(k0, k1 + 1):
                        y = r["yp"] + k * r["P"]
                        cv2.rectangle(a, (int(x0 * g), int((y - 2.5) * g)), (int(x1 * g), int(y * g)), (0, 220, 0), 1)
            cv2.putText(a, "%d/%d %s" % (b, i, "P %.2f" % r["P"] if r else "-"), (3, 14), 0, .45, (0, 255, 255), 1)
            R.append(a[:, :1900])
    W, rad, x, M = 1920, [], 0, []
    for a in R:
        if x + a.shape[1] > W:
            M.append(rad)
            rad, x = [], 0
        rad.append(np.pad(a, ((0, 4), (0, 4), (0, 0))))
        x += a.shape[1] + 4
    M.append(rad)
    cv2.imwrite("/tmp/kontrast.jpg", np.vstack([np.pad(np.hstack(r)[:, :W], ((0, 0), (0, max(0, W - sum(q.shape[1] for q in r))), (0, 0))) for r in M if r]), [1, 86])


if __name__ == "__main__":
    if sys.argv[1:]:
        nahled([int(a) for a in sys.argv[1:]])
    else:
        main()
