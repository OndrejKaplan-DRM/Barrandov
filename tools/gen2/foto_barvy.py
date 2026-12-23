"""Barvy fasád ze skutečných uličních snímků (Panoramax, CC BY-SA 4.0).

Poloha a natočení snímku se zpřesní podle siluety obzoru z výškového modelu, pak se na každé stěně odečtou barvy
v síti patro × 0,6 m tam, kde výhled nekryje dům ani strom. Expozice snímků se srovná přes společné stěny,
absolutní jas podle asfaltu. Výstup foto_barvy.pkl: {(dům, stěna): (barvy R×C×3, váha R×C)} v síti fasady3.
"""
import ctypes
import math
import os
import pickle
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool

import cv2
import numpy as np

from spolecne import DATA, O, OUT, nacti, uloz, vystup

sys.path.insert(0, "/home/claude/barrandov/gen")
AX, AZ = -2304., -1792.                                  # počátek výškového modelu
D = {}


def priprav():
    if D:
        return
    L = ctypes.CDLL("/tmp/fb.so")
    f, d, u = (np.ctypeslib.ndpointer(t, flags="C") for t in (np.float32, np.float64, np.uint8))
    L.obzor.argtypes = [f, ctypes.c_int, ctypes.c_int, *[ctypes.c_double] * 3, ctypes.c_int, ctypes.c_double, ctypes.c_double, f, f]
    L.vidi.argtypes = [f, ctypes.c_int, ctypes.c_int, d, d, d, ctypes.c_int, u]
    D["L"] = L
    H = np.load(DATA + "vysky_dmp_05m.npy").astype(np.float32) - 300
    D["H"] = np.ascontiguousarray(H)
    D["T"] = np.load(DATA + "vysky_dmr_1m.npy", mmap_mode="r")
    import foto
    D["foto"] = foto


def teren(x, z):
    T = D["T"]
    i = np.clip(((np.asarray(x) - AX)).astype(int), 0, T.shape[1] - 1)
    j = np.clip(((np.asarray(z) - AZ)).astype(int), 0, T.shape[0] - 1)
    return T[j, i] - 300.


def obzor(x, y, z, na=1440, r0=5., r1=700.):
    o, q = np.zeros(na, np.float32), np.zeros(na, np.float32)
    H = D["H"]
    D["L"].obzor(H, H.shape[1], H.shape[0], x - AX, y, z - AZ, na, r0, r1, o, q)
    return o, q


def vidi(e, P, N):
    H = D["H"]
    o = np.zeros(len(P), np.uint8)
    q = P.copy()
    q[:, 0] -= AX
    q[:, 2] -= AZ
    D["L"].vidi(H, H.shape[1], H.shape[0], np.array([e[0] - AX, e[1], e[2] - AZ]), np.ascontiguousarray(q), np.ascontiguousarray(N), len(P), o)
    return o > 0


def nebe(im):
    """Výška obzoru ve sloupcích (0 nahoře); im je malý snímek BGR."""
    h, w = im.shape[:2]
    g = cv2.GaussianBlur(im, (0, 0), 1.2)
    m = np.zeros((h + 2, w + 2), np.uint8)
    lum = g.astype(int).sum(2) / 3
    for x in range(4, w - 4, 12):
        if lum[3, x] > 95 and m[4, x + 1] == 0:
            cv2.floodFill(g, m, (x, 3), 0, (3, 3, 3), (4, 4, 4), 4 | cv2.FLOODFILL_MASK_ONLY | (255 << 8))
    m = m[1:-1, 1:-1] > 0
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
    y = np.where(m.all(0), h, np.argmin(m, 0))
    return y.astype(float), m.mean()


def promitni(P, k):
    """Body (x, y, z) → pixel v jednotkách ohniska od středu; k = (x, y, z, azimut, sklon, náklon)."""
    d = P - k[:3]
    a, t, r = k[3:]
    X = d[:, 0] * math.cos(a) + d[:, 2] * math.sin(a)
    Z = d[:, 0] * math.sin(a) - d[:, 2] * math.cos(a)
    Y = d[:, 1]
    y, z = Y * math.cos(t) - Z * math.sin(t), Z * math.cos(t) + Y * math.sin(t)
    z_ = np.where(z > .5, z, np.nan)
    u, v = X / z_, y / z_
    return u * math.cos(r) + v * math.sin(r), -u * math.sin(r) + v * math.cos(r), z


def shoda(S, X, Yo, a, t, r, sig):
    """Shoda siluety: S tangenty obzoru, X sloupce, Yo pozorovaná výška obzoru; vektorově přes a (n)."""
    na = len(S)
    dl = np.arctan(X)[None]
    for _ in range(2):
        q = ((a[:, None] + dl) / (2 * np.pi) * na) % na
        i = q.astype(int)
        f = q - i
        e = S[i % na] * (1 - f) + S[(i + 1) % na] * f
        c, s = np.cos(dl), np.sin(dl)                    # směr (s, e, c) před sklonem
        y, z = e * np.cos(t) - c * np.sin(t), c * np.cos(t) + e * np.sin(t)
        u, v = s / z, y / z
        dl = dl + (X[None] - (u + v * r)) * .9
    d = Yo[None] - (v - u * r)
    return (np.exp(-(d / sig) ** 2) - .55 * np.clip(-d / sig - 1.5, 0, 1) - .10 * np.clip(d / sig - 2, 0, 1)).mean(1)


def poloha(p, im):
    """Zpřesní polohu a natočení snímku; vrací (parametry, skóre, podíl oblohy)."""
    h, w = im.shape[:2]
    f = w / 2 / math.tan(math.radians(p[4]) / 2)
    y, podil = nebe(im)
    if podil < .06:
        return None, 0, podil
    xs = np.arange(6, w - 6, max(1, w // 90))
    ok = (y[xs] > 2) & (y[xs] < h * .8)
    if ok.sum() < 35:
        return None, 0, podil
    X, Yo = (xs[ok] - w / 2) / f, (h / 2 - y[xs[ok]]) / f
    x0, z0 = p[1], -p[2]
    y0 = float(teren(x0, z0)) + 1.5
    S, _ = obzor(x0, y0, z0)
    naj = (-9,)
    a = np.radians(np.arange(0, 360, 1.5))
    pri = -.10 * (1 - np.cos(a - math.radians(p[3] or 0))) if p[3] is not None else 0 * a
    for t in np.radians(np.arange(-12, 13, 2.)):
        q = shoda(S, X, Yo, a, t, 0., .035) + pri
        i = int(q.argmax())
        if q[i] > naj[0]:
            naj = (q[i], a[i], t)
    _, a0, t0 = naj
    b = [-9, x0, y0, z0, a0, t0, 0.]
    for kr, ka, kt, sig in ((2.5, 1.2, 1.2, .022), (1., .5, .5, .012), (.5, .2, .25, .008)):
        c = list(b)
        b[0] = -9
        for ix in (-2, -1, 0, 1, 2):
            for iz in (-2, -1, 0, 1, 2):
                x, z = c[1] + ix * kr, c[3] + iz * kr
                if math.hypot(x - x0, z - z0) > 7.5:
                    continue
                yy = float(teren(x, z)) + 1.5
                S, _ = obzor(x, yy, z)
                A = c[4] + np.radians(np.arange(-3, 4) * ka)
                for t in c[5] + np.radians(np.arange(-2, 3) * kt):
                    for r in (c[6],) if sig > .02 else (c[6] - .008, c[6], c[6] + .008):
                        q = shoda(S, X, Yo, A, t, r, sig) - .0025 * math.hypot(x - x0, z - z0)
                        i = int(q.argmax())
                        if q[i] > b[0]:
                            b = [float(q[i]), x, yy, z, float(A[i]), float(t), float(r)]
    return b[1:], b[0], podil


def steny():
    """Stěny se sítí polí ve scéně: počátek vlevo nahoře, směr doprava, normála."""
    F = vystup("fasady3.pkl")
    S, dom = [], defaultdict(list)
    for (b, i) in F:
        if i < 10000 and b < 890000:                     # vodorovné díly a předsazená průčelí mají barvy z fasady_rucne.py a z modelu
            dom[b].append(i)
    for b, I in dom.items():
        W = pickle.load(open(DATA + "fas/%d.pkl" % b, "rb"))["walls"]
        for i in I:
            r, w = F[b, i], W[i]
            R, C = r["pole"].shape[:2]
            if C < 6 or R < 4:
                continue
            n, ex = np.asarray(w["n"], float), np.asarray(w["ex"], float)
            p = ex * w["u0"] + n * w["d"]
            o = np.array([p[0] - O[0], float(w["z1"]) - 300, O[1] - p[1]])
            S.append(dict(b=b, i=i, o=o, ex=np.array([ex[0], 0, -ex[1]]), n=np.array([n[0], -n[1]]), P=float(r["P"]), yp=float(r["yp"]), R=R, C=C, sir=C * .3, vaha=np.where(np.isfinite(r["pole"][..., 0]), r["vaha"], 0)))
    return S


def sit_steny(s):
    """Středy buněk (řádek × 0,6 m) → body, řádky, dvojsloupce."""
    r, c = np.meshgrid(np.arange(s["R"]), np.arange(s["C"] // 2), indexing="ij")
    r, c = r.ravel(), c.ravel()
    k, pas = r // 2, r % 2
    hF = np.where(pas == 1, .45, (.9 + s["P"]) / 2)
    y = s["yp"] + k * s["P"] - hF
    P = s["o"] + s["ex"] * ((c * 2 + 1) * .3)[:, None]
    P = np.c_[P[:, 0], s["o"][1] - y, P[:, 2]]
    v = s["vaha"]
    w = np.minimum(v[r, c * 2], v[r, np.minimum(c * 2 + 1, s["C"] - 1)])
    return P, r, c, w


def lin(v):
    v = v.astype(np.float32) / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


def snimek(p):
    """Jeden snímek: poloha a odečty barev na viditelných stěnách."""
    priprav()
    F = D["foto"]
    try:
        fn = F.soubor(p, "sd")
        im = cv2.imread(fn) if fn else None
        if im is None:
            return None
        sm = cv2.resize(im, (512, round(512 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA)
        k, q, _ = poloha(p, sm)
        if k is None or q < .15:
            return (p[0], None, q, None, None, None)
        k = np.array(k)
        H, W = im.shape[:2]
        f = W / 2 / math.tan(math.radians(p[4]) / 2)
        y, _ = nebe(sm)
        nb = np.concatenate([sm[:max(2, int(y[x]) - 6), x].reshape(-1, 3)[::7] for x in range(10, 500, 25) if y[x] > 14] or [np.zeros((1, 3))])
        nb = lin(np.median(nb, 0))[::-1]
        out = []
        for j in D["okoli"].query_ball_point(k[[0, 2]], 230):
            s = D["S"][j]
            c = s["o"][[0, 2]] + s["ex"][[0, 2]] * s["sir"] / 2
            d = k[[0, 2]] - c
            L = np.hypot(*d)
            if L < 5 or (d @ s["n"]) / L < .2 and L > s["sir"]:
                continue
            P, r, cc, w = D["sit"][j]
            u, v, z = promitni(P, k)
            m = (z > 3) & (np.abs(u) < W / 2 / f * .97) & (np.abs(v) < H / 2 / f * .97) & (w > 0)
            if m.sum() < 8:
                continue
            e = k[:3] - P
            co = (e[:, 0] * s["n"][0] + e[:, 2] * s["n"][1]) / np.linalg.norm(e, axis=1)
            m &= (co > .17) & (z / f < .16)              # aspoň ~6 bodů na metr
            i = np.flatnonzero(m)
            if len(i) < 8:
                continue
            i = i[vidi(k[:3], P[i], np.broadcast_to(s["n"], (len(i), 2)))]
            if len(i) < 8:
                continue
            V = []
            for a, b in ((0, 0), (-.16, 0), (.16, 0), (0, .16), (0, -.16)):
                u, v, z = promitni(P[i] + s["ex"] * a + [0, b, 0], k)
                V.append(im[np.clip((H / 2 - v * f).round().astype(int), 0, H - 1), np.clip((W / 2 + u * f).round().astype(int), 0, W - 1)])
            V = np.median(np.stack(V), 0)[:, ::-1]
            l = V.max(1)
            ok = (l > 14) & (l < 250)
            if ok.sum() < 8:
                continue
            i = i[ok]
            out.append((j, r[i].astype(np.uint8), cc[i].astype(np.uint16), lin(V[ok]).astype(np.float32), (f / z[ok] * co[i]).astype(np.float32)))
        # asfalt před autem
        sil = None
        d = np.arange(6, 20, .7)
        g = np.array([(k[0] + math.sin(k[3]) * a + math.cos(k[3]) * b, k[2] - math.cos(k[3]) * a + math.sin(k[3]) * b) for a in d for b in np.arange(-2, 2.1, .5)])
        tr = D["tr"]
        a, b = (g[:, 0] - D["x0"]) * 2, (g[:, 1] - D["z0"]) * 2
        je = (a >= 0) & (b >= 0) & (a < tr.shape[1]) & (b < tr.shape[0])
        g = g[je][np.isin(tr[b[je].astype(int), a[je].astype(int)] - 1, (3, 5))]
        if len(g) > 25:
            u, v, z = promitni(np.c_[g[:, 0], teren(g[:, 0], g[:, 1]), g[:, 1]], k)
            m = (z > 2) & (np.abs(u) < W / 2 / f) & (np.abs(v) < H / 2 / f)
            if m.sum() > 20:
                q_ = im[(H / 2 - v[m] * f).astype(int), (W / 2 + u[m] * f).astype(int)][:, ::-1]
                sil = lin(np.median(q_, 0))
        return (p[0], k, q, out, nb, sil)
    except Exception as e:
        print("snímek", p[0], repr(e)[:120], flush=True)
        return None


def pomocne():
    from scipy.spatial import cKDTree
    from spolecne import X0, Z0
    D["S"] = steny()
    D["sit"] = [sit_steny(s) for s in D["S"]]
    D["okoli"] = cKDTree([s["o"][[0, 2]] + s["ex"][[0, 2]] * s["sir"] / 2 for s in D["S"]])
    D["tr"], D["x0"], D["z0"] = np.load(OUT + "trida.npy", mmap_mode="r"), X0, Z0


def vyber(nej=1100, na_stenu=4):
    """Hladový výběr snímků, které dohromady pokryjí stěny."""
    F = D["foto"]
    S = D["S"]
    P = [p for p in F.P if p[4] and 50 < p[4] < 90 and p[3] is not None]
    videt, sada = [], set()
    # zkušební body: tři výšky a dvě místa na šířku každé stěny
    st = np.array([s["o"] + s["ex"] * s["sir"] * .5 - [0, s["P"] * s["R"] / 2 * .5, 0] for s in S])
    zk = np.array([[s["o"] + s["ex"] * s["sir"] * a - [0, s["P"] * s["R"] / 2 * h, 0] for h in (.12, .4, .7) for a in (.25, .75)] for s in S])
    N = np.array([s["n"] for s in S])
    for p in P:
        key = (round(p[1] / 7), round(p[2] / 7), round(p[3] / 30) % 12)
        if key in sada:
            continue
        j = np.array(D["okoli"].query_ball_point([p[1], -p[2]], 215), int)
        if not len(j):
            continue
        e = np.array([p[1], float(teren(p[1], -p[2])) + 1.5, -p[2]])
        d = st[j] - e
        L = np.hypot(d[:, 0], d[:, 2])
        az = np.degrees(np.arctan2(d[:, 0], -d[:, 2]))
        co = -(d[:, 0] * N[j, 0] + d[:, 2] * N[j, 1]) / np.maximum(L, .1)
        m = (np.abs((az - p[3] + 180) % 360 - 180) < 35) & (co > .22) & (L > 10) & (np.degrees(np.arctan2(d[:, 1], L)) < 25)
        j, L, co = j[m], L[m], co[m]
        if not len(j):
            continue
        v = vidi(e, zk[j].reshape(-1, 3), np.repeat(N[j], 6, 0)).reshape(-1, 6).mean(1)
        if (v > .15).any():
            sada.add(key)
            v_ = v > .15
            videt.append((p, j[v_], (v * co * np.minimum(1, 90 / L))[v_]))
    pok = np.zeros(len(S))
    plocha = np.array([min(s["sir"] * s["R"], 400) for s in S])
    V, zb = [], list(range(len(videt)))
    zisk = np.array([1e9] * len(videt))
    import heapq
    q = [(-1e9, a) for a in zb]
    heapq.heapify(q)
    while q and len(V) < nej:
        _, a = heapq.heappop(q)
        p, j, w = videt[a]
        z = float((plocha[j] * w * np.clip(1 - pok[j] / na_stenu, 0, 1)).sum())
        if q and z < -q[0][0] - 1e-9:
            heapq.heappush(q, (-z, a))
            continue
        if z < 25:
            break
        V.append(p)
        pok[j] += w * 1.6
    print("snímků k výběru", len(videt), "vybráno", len(V), "stěn s pokrytím", int((pok > .5).sum()), "z", len(S), flush=True)
    return V


def main():
    priprav()
    pomocne()
    V = vyber()
    F = D["foto"]
    with ThreadPoolExecutor(8) as t:
        for n, _ in enumerate(t.map(lambda p: F.soubor(p, "sd"), V)):
            if n % 200 == 0:
                print("staženo", n, flush=True)
    R = []
    with Pool(2) as p:
        for n, r in enumerate(p.imap_unordered(snimek, V, chunksize=4)):
            if r:
                R.append(r)
            if n % 50 == 0:
                print(n, "použitelných", sum(1 for x in R if x[1] is not None), flush=True)
    uloz("foto_odecty.pkl", dict(steny=[(s["b"], s["i"], s["R"], s["C"]) for s in D["S"]], odecty=R))
    print("hotovo", len(R), "použitelných", sum(1 for x in R if x[1] is not None))


if __name__ == "__main__":
    main()
