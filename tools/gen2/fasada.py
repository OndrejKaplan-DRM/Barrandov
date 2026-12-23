"""Fasády: snímek a hloubka stěny z 3D modelu → pravidelná mřížka pater a sloupců (okna, lodžie, barvy).

Stěna se složí po patrech přes sebe; medián přes patra odstraní závěsy, odlesky i větve a zbude čistý vzor jednoho patra.
"""
import glob
import os
import pickle
import sys

import cv2
import numpy as np

sys.path.insert(0, "/home/claude/barrandov/gen")
import okna  # noqa: E402

from spolecne import DATA  # noqa: E402

RES = okna.RES
LW = np.float32([.2126, .7152, .0722])


def perioda(domy):
    """Výška patra domu z odhadů jednotlivých stěn."""
    v, w = [], []
    for s in domy["walls"]:
        if not s.get("hid") and s.get("q", 0) > .12 and s.get("fh", 0) > 0:
            v.append(float(s["fh"]))
            w.append(float(s["q"]) * s["area"])
    if not v:
        return None
    v, w = np.array(v), np.array(w)
    o = np.argsort(v)
    p = v[o][np.searchsorted(np.cumsum(w[o]), w.sum() / 2)]
    return 2.8 if abs(p - 2.8) < .07 else round(p, 2)


def srovnej(s):
    """Stěna s hloubkou počítanou od skutečné zdi, ne od roviny modelu. Vrací (stěna, o kolik se zeď posunula)."""
    if os.environ.get("BEZ_SROVNANI"):                   # druhá sada čtení pro výběr lepšího rozvržení (fasady5.py)
        return s, 0.
    z = cv2.imdecode(s["z"], 0)
    d = (z[z > 0].astype(np.float32) - 1) / 254 * 4.2 - 2.6
    d = d[(d > -2.4) & (d < 1.55)]
    if len(d) < 80:
        return s, 0.
    h, k = np.histogram(d, np.arange(-2.4, 1.61, .1))
    m = float(k[int(np.argmax(np.convolve(h, [1, 1, 1], "same")))] + .05)
    if abs(m) < .25:
        return s, 0.
    q = np.where(z > 0, np.clip(np.round(z - m / 4.2 * 254), 1, 255), 0).astype(np.uint8)
    return dict(s, z=cv2.imencode(".png", q)[1]), m


def sloz(a, d, ok, zs, P):
    """Patra přes sebe: S[k, řádek, sloupec, 3], hloubka, platnost. Řádek 0 = horní hrana patra počítaná od z1."""
    H, W = ok.shape
    n = int(round(P / RES))
    K = int(np.floor((zs + .02) / P))
    if K < 1:
        return None
    y = (np.arange(K)[:, None] * P + (np.arange(n) + .5) * P / n) / RES - .5
    my = np.float32(np.repeat(y.reshape(-1, 1), W, 1))
    mx = np.float32(np.repeat(np.arange(W)[None], K * n, 0))
    S = cv2.remap(a.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(K, n, W, 3)
    D = cv2.remap(d.astype(np.float32), mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE).reshape(K, n, W)
    V = cv2.remap(ok.astype(np.uint8), mx, my, cv2.INTER_NEAREST).reshape(K, n, W) > 0
    return S, D, V, K, n


def med(S, V):
    x = np.where(V[..., None] if S.ndim == 4 else V, S, np.nan)
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return np.nanmedian(x, 0)


def useky(b, mez=0):
    z = np.flatnonzero(np.diff(np.r_[0, np.asarray(b, int), 0]))
    U = [list(q) for q in zip(z[::2], z[1::2])]
    o = []
    for u in U:
        if o and u[0] - o[-1][1] <= mez:
            o[-1][1] = u[1]
        else:
            o.append(u)
    return o


def rozbor(w, P):
    """Vrátí popis stěny: patra, sloupce (x0, x1, y0, y1, druh, výskyt po patrech), barvy buněk."""
    im, d = okna.load(w)
    a, ok, sh = okna.delight(im, d, w["n"])
    zs = w["z1"] - w["z0"]
    dat = d > -2.4
    q = sloz(a, d, dat, zs, P)
    if q is None:
        return None
    S, D, V, K, n = q
    W = V.shape[2]
    # střední patra bez přízemí
    uz = slice(0, max(1, K - 1)) if K >= 4 else slice(0, K)
    M = med(S[uz], V[uz])
    Dm = med(D[uz], V[uz])
    vid = V[uz].mean(0)
    L = S @ LW
    Lm = M @ LW
    mad = med(np.abs(L[uz] - Lm[None]), V[uz])
    M, Dm, mad, Lm = (np.nan_to_num(x, nan=np.nanmedian(x) if np.isfinite(x).any() else 0) for x in (M, Dm, mad, Lm))
    dz = float(np.median(Dm))
    # klidné řádky každého sloupce = barva zdi
    neklid = mad / np.maximum(Lm, .03) + .8 * np.clip(dz - Dm - .05, 0, .5)
    k = max(3, int(.5 / RES))
    t2 = np.concatenate([neklid, neklid[:k]], 0)
    kl = np.stack([t2[i:i + k].mean(0) for i in range(n)])
    i0 = kl.argmin(0)
    zed = np.stack([np.median(np.concatenate([M, M])[i0[c]:i0[c] + k, c], 0) for c in range(W)])
    # vyhladit po sloupcích (medián 0,7 m)
    zed = cv2.medianBlur(np.float32(np.clip(zed, 0, 2))[None], 5)[0] if W > 9 else zed
    rozd = np.abs(M - zed[None]).sum(2) / np.maximum(zed.sum(1)[None], .06)
    A = np.clip(rozd, 0, 1) * .9 + np.clip(neklid, 0, 1) * 1.1 + np.clip((dz - Dm - .07) * 1.6, 0, 1)
    A = cv2.GaussianBlur(np.concatenate([A, A, A]), (0, 0), 1.0)[n:2 * n]
    return dict(M=M, D=Dm, A=A, zed=zed, mad=mad, dz=dz, K=K, n=n, S=S, DD=D, V=V, W=W, vid=vid, sh=sh, a=a)


def snap(v, kroky=((.3, .09), (.15, .05))):
    """Rozměr na stavební modul, pokud je k němu blízko."""
    for k, t in kroky:
        r = round(v / k) * k
        if abs(r - v) <= t and r > 0:
            return r
    return round(v, 2)


def okna_patra(r):
    """Obdélníky oken a pásy lodžií v jednom patře vzoru. x od levého kraje stěny, y od horní hrany patra dolů (cyklicky)."""
    M, D, zed, mad, dz, n, W = (r[k] for k in ("M", "D", "zed", "mad", "dz", "n", "W"))
    Lm = np.maximum(M @ LW, .02)
    roz = np.abs(np.log(np.maximum(M, .01)) - np.log(np.maximum(zed, .01))[None]).mean(2)
    f = np.clip(roz * 1.3, 0, 1) + np.clip(mad / Lm * 1.2, 0, .8) + np.clip((dz - D - .06) * 1.5, 0, .8)
    return najdi(f, D - dz, n, W)


def najdi(f, D, n, W):
    """Totéž z mapy neklidu f a hloubky D (vůči rovině zdi)."""
    f3 = cv2.GaussianBlur(np.concatenate([f, f, f]).astype(np.float32), (0, 0), .8)
    D3 = cv2.GaussianBlur(np.concatenate([D, D, D]).astype(np.float32), (0, 0), 1)
    # pásy lodžií: sloupec nemá žádné klidné místo, nebo je v něm hluboký výklenek
    k = max(3, int(.45 / RES))
    kl = np.stack([f3[n + i:n + i + k].mean(0) for i in range(n)])
    q = cv2.medianBlur(np.float32(kl.min(0))[None], 5)[0] if W > 9 else kl.min(0)
    dmin, dmax = np.percentile(D3[n:2 * n], 6, 0), np.percentile(D3[n:2 * n], 94, 0)
    zaklad = float(np.median(q))
    lod = (q > max(.30, 2.2 * min(zaklad, .3))) | (dmin < -.55) & (dmax - dmin > .5) | (dmax - dmin > 1.0)
    lod = cv2.morphologyEx(lod.astype(np.uint8)[None], cv2.MORPH_CLOSE, np.ones((1, 9), np.uint8))
    lod = cv2.morphologyEx(lod, cv2.MORPH_OPEN, np.ones((1, 15), np.uint8))[0] > 0
    out = []
    for a, b in useky(lod):
        if (b - a) * RES < 1.4:
            lod[a:b] = False
            continue
        out.append(dict(druh="lodzie", x0=a * RES, x1=b * RES, y0=0., y1=0., dmin=float(np.percentile(dmin[a:b], 25)), dmax=float(np.percentile(dmax[a:b], 75)), sk=1.))
    # okna: nejstabilnější obdélníky přes několik prahů
    g = f3.copy()
    g[:, lod] = 0
    I = cv2.integral(g)
    def sr(x0, y0, x1, y1):
        x0, x1 = max(0, x0), min(W, x1)
        y0, y1 = max(0, y0), min(3 * n, y1)
        return ((I[y1, x1] - I[y0, x1] - I[y1, x0] + I[y0, x0]) / max(1, (x1 - x0) * (y1 - y0))) if x1 > x0 and y1 > y0 else 0
    kand = []
    for t in np.arange(.10, 1.0, .045):
        B = (g > t).astype(np.uint8)
        B = cv2.morphologyEx(B, cv2.MORPH_CLOSE, np.ones((4, 4), np.uint8))
        B = cv2.morphologyEx(B, cv2.MORPH_OPEN, np.ones((4, 4), np.uint8))
        nc, lab, st, _ = cv2.connectedComponentsWithStats(B, connectivity=4)
        for c in range(1, nc):
            x, y, w, h, ar = st[c]
            if not n <= y + h / 2 < 2 * n or w * RES < .4 or h * RES < .4 or h * RES > 2.5 or w * RES > 5.2:
                continue
            m = lab[y:y + h, x:x + w] == c
            px, py = m.mean(0), m.mean(1)
            X = np.flatnonzero(px > .5 * np.percentile(px, 85))
            Y = np.flatnonzero(py > .5 * np.percentile(py, 85))
            x0, x1, y0, y1 = x + X[0], x + X[-1] + 1, y + Y[0], y + Y[-1] + 1
            if (x1 - x0) * RES < .4 or (y1 - y0) * RES < .4:
                continue
            vn = sr(x0, y0, x1, y1)
            e = 3
            ven = max(sr(x0 - e, y0, x0 - 1, y1), sr(x1 + 1, y0, x1 + e, y1)) * .5 + .25 * (sr(x0, y0 - e, x1, y0 - 1) + sr(x0, y1 + 1, x1, y1 + e))
            pl = m[Y[0]:Y[-1] + 1, X[0]:X[-1] + 1].mean()
            hh = (y1 - y0) * RES
            sk = (vn - ven) * pl * min(1, (x1 - x0) * RES / .9) ** .3 * (1 if .55 < hh < 2.0 else .6)
            kand.append((sk, x0, y0, x1, y1, pl))
    kand.sort(key=lambda t: -t[0])
    vyb = []
    for k_ in kand:
        sk, x0, y0, x1, y1, pl = k_
        if sk < .085:
            break
        if any(min(x1, v[3]) - max(x0, v[1]) > 1 and min(y1, v[4]) - max(y0, v[2]) > 1 for v in vyb):
            continue
        # vzor se opakuje po patře: překryv s kopií o patro výš nebo níž
        if any(min(x1, v[3]) - max(x0, v[1]) > 1 and min(y1 + s, v[4]) - max(y0 + s, v[2]) > 1 for v in vyb for s in (-n, n)):
            continue
        vyb.append(k_)
    for sk, x0, y0, x1, y1, pl in vyb:
        out.append(dict(druh="okno", x0=x0 * RES, x1=x1 * RES, y0=(y0 - n) * RES, y1=(y1 - n) * RES, sk=float(sk), dmin=float(np.percentile(D3[y0:y1, x0:x1], 10)), dmax=0.))
    return out, zaklad


def srgb(x):
    return okna.srgb(x)


def ukaz(b, r, O, t, k=4):
    """Vzor patra dvakrát pod sebou s nalezenými obdélníky."""
    n = r["n"]
    m = np.concatenate([r["M"], r["M"]])
    v = cv2.resize(srgb(m)[:, :, ::-1], None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR)
    for o in O:
        if o["druh"] == "lodzie":
            cv2.rectangle(v, (int(o["x0"] / RES * k), 2), (int(o["x1"] / RES * k), v.shape[0] - 3), (0, 220, 0), 2)
            cv2.putText(v, "%.1f %.1f" % (o["dmin"], o["dmax"]), (int(o["x0"] / RES * k) + 3, v.shape[0] - 8), 0, .4, (0, 255, 0), 1, cv2.LINE_AA)
            continue
        for s in (0, n * RES):
            cv2.rectangle(v, (int(o["x0"] / RES * k), int((o["y0"] + s) / RES * k)), (int(o["x1"] / RES * k), int((o["y1"] + s) / RES * k)), (0, 0, 255), 2)
    cv2.putText(v, "%s K%d t%.2f" % (b, r["K"], t), (4, 13), 0, .45, (255, 0, 255), 1, cv2.LINE_AA)
    return v


if __name__ == "__main__":
    import random
    ids = sys.argv[2:]
    if ids[0] == "vzorek":
        F = [f for f in glob.glob(DATA + "fas/*.pkl")]
        random.Random(int(ids[1])).shuffle(F)
        ids = []
        for f in F:
            w = pickle.load(open(f, "rb"))
            z = max((s["z1"] - s["z0"] for s in w["walls"]), default=0)
            if z > 14 and sum(s["area"] for s in w["walls"]) > 700:
                ids.append(w["id"])
            if len(ids) >= int(sys.argv[4]):
                break
    L = []
    for b in ids:
        w = pickle.load(open(DATA + "fas/%s.pkl" % b, "rb"))
        w2 = pickle.load(open(DATA + "fas2/%s.pkl" % b, "rb"))
        P = perioda(w2)
        for i, s in enumerate(w["walls"]):
            if s["area"] < 90 or w2["walls"][i].get("hid") or w2["walls"][i].get("vis", 0) < .3 or not P:
                continue
            r = rozbor(s, P)
            if r is None:
                continue
            O, t = okna_patra(r)
            L.append(ukaz("%s/%d %.2f" % (b, i, P), r, O, t, 3))
    # poskládat do řádků šířky 2400
    R, x = [[]], 0
    for v in L:
        if x + v.shape[1] > 2400 and R[-1]:
            R.append([])
            x = 0
        R[-1].append(v)
        x += v.shape[1] + 8
    H = []
    for q in R:
        m = max(v.shape[0] for v in q)
        z = np.hstack([np.pad(v, ((0, m - v.shape[0] + 6), (0, 8), (0, 0))) for v in q])
        H.append(np.pad(z, ((0, 0), (0, max(0, 2400 - z.shape[1])), (0, 0)))[:, :2400])
    cv2.imwrite(sys.argv[1], np.vstack(H), [1, 88])
    print(len(L), "stěn")
