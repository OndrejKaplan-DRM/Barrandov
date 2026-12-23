"""Hmoty domu z měření povrchu: rovné a šikmé plochy střechy → srovnané obrysy → hranoly, které stojí na sobě.

Používají domy_dnes.py (celé domy, které 3D model města má jinak) a nastavby.py (kusy, které jen chybějí).
"""
import ctypes
import os
import subprocess
import tempfile

import cv2
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString, Polygon

from spolecne import DATA, OUT, X0, X1, Z0, Z1

K = .5                                                   # krok mřížky měření


def povrch():
    """Model povrchu a dnešní terén (výška − 300 m) po půl metru v celé oblasti."""
    a, b, w, h = int((X0 + 2304) * 2), int((Z0 + 1792) * 2), int(X1 - X0) * 2, int(Z1 - Z0) * 2
    H = np.asarray(np.load(DATA + "vysky_dmp_05m.npy", mmap_mode="r")[b:b + h, a:a + w], np.float32) - 300
    T = np.asarray(np.load(OUT + "dmr_dnes.npy", mmap_mode="r")[b // 2:(b + h) // 2, a // 2:(a + w) // 2], np.float32) - 300
    return H, cv2.resize(T, (w, h), interpolation=cv2.INTER_LINEAR)


def rasterizuj():
    """Funkce v C, která z trojúhelníků udělá výškový obraz při pohledu shora."""
    so = os.path.join(tempfile.gettempdir(), "vyska3d.so")
    zde = os.path.dirname(os.path.abspath(__file__))
    subprocess.check_call(["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-o", so, os.path.join(zde, "..", "sondy", "vyska3d.c"), "-lm"])
    f = ctypes.CDLL(so).vyska3d
    F = np.ctypeslib.ndpointer(np.float32, flags="C")
    f.argtypes = [F, ctypes.c_int, F, ctypes.c_int, ctypes.c_int] + [ctypes.c_float] * 3
    return f


def okno(g, okraj=6):
    x0, z0, x1, z1 = g.bounds
    a, b = max(int((x0 - X0) / K) - okraj, 0), max(int((z0 - Z0) / K) - okraj, 0)
    return a, b, min(int((x1 - X0) / K) + okraj + 1, int((X1 - X0) / K)), min(int((z1 - Z0) / K) + okraj + 1, int((Z1 - Z0) / K))


def maska(g, a, b, c, d, krat=1):
    """Mnohoúhelník do výřezu mřížky (krat = jemnější mřížka)."""
    m = np.zeros(((d - b) * krat, (c - a) * krat), np.uint8)
    k = K / krat
    for q in shapely.get_parts(g):
        if q.geom_type == "Polygon" and not q.is_empty:
            cv2.fillPoly(m, [np.round(((np.asarray(r.coords)[:, :2] - (X0 + a * K, Z0 + b * K)) / k - .5) * 16).astype(np.int32) for r in (q.exterior, *q.interiors)], 1, 8, 4)
    return m


def vyska_nad_zemi(p, H, T):
    """Medián výšky povrchu nad terénem na půdorysu (0, když je mimo měření)."""
    v = []
    for g in shapely.get_parts(shapely.make_valid(p)):
        if g.geom_type == "Polygon" and g.area > 1:
            a, b, c, d = okno(g, 1)
            m = maska(g, a, b, c, d) > 0
            v.append((H[b:d, a:c] - T[b:d, a:c])[m])
    v = np.concatenate(v) if v else np.zeros(0)
    return float(np.median(v)) if len(v) else 0.


def smer(g):
    """Hlavní směr domu: úhel (0–90°) s největší délkou obrysových hran."""
    h = np.zeros(180)
    for q in shapely.get_parts(g):
        v = np.diff(np.asarray(q.exterior.coords)[:, :2], axis=0)
        l = np.hypot(*v.T)
        np.add.at(h, (np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 90 * 2).astype(int) % 180, l)
    h = np.convolve(np.r_[h[-4:], h, h[:4]], [1, 2, 3, 4, 5, 4, 3, 2, 1], "valid")
    return np.radians(int(np.argmax(h)) / 2 + .25)


def srovnej(p, uh, mez=14., kratka=1.5):
    """Obrys z mřížky → rovné hrany: přichytí je do hlavních směrů domu a krátké schody mezi nimi zruší.
    uh je úhel, nebo funkce místa (zahnutý dům má v každém místě jiný směr)."""
    q = p.simplify(.75)
    if q.geom_type != "Polygon" or q.is_empty:
        return p
    c = np.asarray(q.exterior.coords)[:-1]
    if len(c) < 3:
        return p
    H = []                                               # hrany: (směr, posun kolmo, délka)
    for a, b in zip(c, np.roll(c, -1, 0)):
        v = b - a
        l = float(np.hypot(*v))
        if l < .05:
            continue
        t = np.arctan2(v[1], v[0])
        r = (t - (uh((a + b) / 2) if callable(uh) else uh) + np.pi / 4) % (np.pi / 2) - np.pi / 4
        if abs(np.degrees(r)) < mez:
            t -= r
        n = np.array([-np.sin(t), np.cos(t)])
        H.append([t, float(n @ (a + b) / 2), l])
    for _ in range(40):                                  # sloučit sousední rovnoběžné hrany a vypustit kratičké
        if len(H) < 4:
            break
        zm = False
        for i in range(len(H)):
            j = (i + 1) % len(H)
            d = abs((H[i][0] - H[j][0] + np.pi) % (2 * np.pi) - np.pi)
            if d < .12:
                s = H[i][2] + H[j][2]
                H[i] = [H[i][0] if H[i][2] > H[j][2] else H[j][0], (H[i][1] * H[i][2] + H[j][1] * H[j][2]) / s, s]
                H.pop(j)
                zm = True
                break
        if zm:
            continue
        i = min(range(len(H)), key=lambda i: H[i][2])
        if H[i][2] > kratka:
            break
        H.pop(i)
    if len(H) < 3:
        return p
    o = []
    for (t1, d1, _), (t2, d2, _) in zip(H, H[1:] + H[:1]):
        D = np.sin(t2 - t1)
        if abs(D) < .15:                                 # skoro rovnoběžné po vypuštění schodu: kolmý přechod uprostřed
            return p.simplify(.75)
        # n1·x = d1, n2·x = d2
        o.append([(d1 * np.cos(t2) - d2 * np.cos(t1)) / -D * -1, (d1 * np.sin(t2) - d2 * np.sin(t1)) / D])
    r = Polygon(o).buffer(0)
    if r.geom_type != "Polygon" or r.is_empty or shapely.area(shapely.intersection(r, p)) < .82 * shapely.union(r, p).area:
        return p.simplify(.75)
    return r


def obrys(m, a, b, krat=4):
    """Maska (jemná mřížka) → mnohoúhelníky."""
    C, H = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    o = []
    for i, c in enumerate(C):
        if H[0][i][3] >= 0 or len(c) < 4:
            continue
        f = lambda q: (q[:, 0].astype(float) + .5) * K / krat + (X0 + a * K, Z0 + b * K)
        d = []
        j = H[0][i][2]
        while j >= 0:
            if len(C[j]) > 3 and abs(cv2.contourArea(C[j])) * (K / krat) ** 2 > 9:
                d.append(f(C[j]))
            j = H[0][j][0]
        p = Polygon(f(c), d).buffer(K / krat / 2, join_style="mitre")
        o += [q for q in shapely.get_parts(p) if q.geom_type == "Polygon" and q.area > 8]
    return o


def sklon(h, n=5):
    """Místní rovina: odchylka od ní a sklon (m na metr) v každém bodě."""
    j, t = np.full(n, 1 / n, np.float32), (np.arange(n, dtype=np.float32) - n // 2) * K
    q = h - cv2.blur(h, (31, 31))
    f = lambda a, kx, ky: cv2.sepFilter2D(a, -1, kx, ky, borderType=cv2.BORDER_REPLICATE)
    v = float((t * t).mean())
    cx, cz = f(q, t / n, j), f(q, j, t / n)
    r = f(q * q, j, j) - f(q, j, j) ** 2 - cx ** 2 / v - cz ** 2 / v
    return np.sqrt(np.maximum(r, 0)), np.hypot(cx, cz) / v


def urovne(h, m, volne):
    """Rovné plochy střechy: značky (0 = nic) a jejich výšky. Drobnosti (komíny, hlavice) zmizí v okolí."""
    g = cv2.medianBlur(np.where(m > 0, h, h[m > 0].min() - 9).astype(np.float32), 5)
    gx, gz = cv2.Sobel(g, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(g, cv2.CV_32F, 0, 1, scale=.125)
    rov = ((np.hypot(gx, gz) < .16) & (m > 0) & volne).astype(np.uint8)
    n, L = cv2.connectedComponents(rov, connectivity=4)
    Z = np.zeros(h.shape, np.int32)
    k = 0
    V = [0.]
    for i in range(1, n):
        c = L == i
        for _ in range(4):                               # plochy, které jen pozvolna přecházejí, rozdělit podle výšky
            if c.sum() < 40:
                break
            s = np.sort(g[c])
            if np.ptp(s) < 1.6:
                y = float(s[len(s) // 2])
            else:
                q, e = np.histogram(s, np.arange(s[0], s[-1] + .8, .4))
                y = float(e[np.argmax(np.convolve(q, [1, 1, 1], "same"))] + .2)
            d = c & (np.abs(g - y) < .8)
            if d.sum() < 40:
                break
            k += 1
            Z[d] = k
            V.append(float(np.median(g[d])))
            c = c & ~d
    return Z, np.array(V)


def _plny(p):
    """Tvar bez cárů: plocha proti nejmenšímu obdélníku."""
    r = p.minimum_rotated_rectangle.area
    return p.area / r if r else 0.


def _jemne(R, M4, kr=4):
    """Maska po půl metru → jemná maska dotažená až k obrysu domu (měření má hranu rozmazanou o metr dovnitř)."""
    r = cv2.resize(R.astype(np.float32), None, fx=kr, fy=kr, interpolation=cv2.INTER_LINEAR)
    r = (cv2.GaussianBlur(r, (0, 0), 2.2) > .5).astype(np.uint8)
    e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
    pas = (M4 > 0) & (cv2.erode(M4, np.ones((11, 11), np.uint8)) == 0)
    r |= (pas & (cv2.dilate(r, e) > 0)).astype(np.uint8)
    ven = (M4 == 0) & (cv2.dilate(r, e) > 0)
    return cv2.morphologyEx((r | ven).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))


def slouc(Z, V):
    """Plochy do 1,5 m od sebe, které se liší o méně než 0,75 m, jsou jedna střecha. Stejně vysoké střechy na opačných koncích domu ne:
    dům na svahu má po délce mnoho úrovní a řetěz blízkých výšek by z nich udělal jednu."""
    n = len(V)
    pl, y = np.bincount(Z.ravel(), minlength=n).astype(float), V.astype(float).copy()
    S, e = set(), np.ones((7, 7), np.uint8)
    for i in range(1, n):
        for j in np.unique(Z[cv2.dilate((Z == i).astype(np.uint8), e) > 0]):
            if j > 0 and j != i:
                S.add((min(i, int(j)), max(i, int(j))))
    kam = np.arange(n)
    while S:
        r, a, b = min((abs(y[a] - y[b]), a, b) for a, b in S)
        if r >= .75:
            break
        y[a], pl[a] = (y[a] * pl[a] + y[b] * pl[b]) / (pl[a] + pl[b]), pl[a] + pl[b]
        kam[kam == b] = a
        S = {(min(u, v), max(u, v)) for u, v in (((a if u == b else u), (a if v == b else v)) for u, v in S) if u != v}
    k = [i for i in np.unique(kam) if i]
    k.sort(key=lambda i: y[i])
    nove = np.zeros(n, int)
    for q, i in enumerate(k):
        nove[kam == i] = q + 1
    nove[0] = 0
    return nove[Z], np.r_[0., y[k]]


def rez(g, q, p):
    """Část domu g podle srovnaného tvaru q a surové masky p: dům se rozřízne vnitřními hranami, fasády zůstanou přesně podle obrysu."""
    c = np.asarray(q.exterior.coords)[:-1]
    vn, L, n = g.buffer(-.7), [], len(c)
    l = np.hypot(*(np.roll(c, -1, 0) - c).T)
    s = shapely.length(shapely.intersection(shapely.linestrings(np.stack([c, np.roll(c, -1, 0)], 1)), vn))
    k = (l > 1.) & (s > .8) & (s > .35 * l)              # hrany uvnitř domu
    for i in np.flatnonzero(k & ~np.roll(k, 1)):         # souvislý řez; drobný zlom uprostřed vznikl jen z různého směru obou fasád
        r = [c[i]]
        while k[i % n] and len(r) <= n:
            r.append(c[(i + 1) % n])
            i += 1
        r = np.asarray(LineString(r).simplify(2.2).coords)
        for a, b in zip(r[:-1], r[1:]):
            e = (b - a) / max(np.hypot(*(b - a)), 1e-6)
            L.append(LineString([a - e * 2.5, b + e * 2.5]))
    if k.all():                                          # celý tvar uvnitř domu
        L = [LineString([a, b]) for a, b in zip(c, np.roll(c, -1, 0))]
    if not L:
        return g if shapely.area(shapely.intersection(g, p)) > .5 * g.area else None
    k = shapely.get_parts(shapely.polygonize(shapely.get_parts(shapely.node(shapely.union_all([g.boundary, *L])))))
    k = [t for t in k if t.area > .01 and g.contains(t.representative_point()) and shapely.area(shapely.intersection(t, p)) > .5 * t.area]
    return shapely.union_all(k, grid_size=.001) if k else None


def stupne(h, t, m, M4, g, uh, volne, a, b, prazdny):
    """Dům jako strom úrovní: každá rovná plocha i s vyššími, které na ní stojí. Pro domy na svahu a zahnuté domy s mnoha výškami."""
    Z, V = urovne(h, m, volne)
    if len(V) < 2:
        return []
    Z, Y = slouc(Z, V)
    W = np.stack([cv2.distanceTransform((Z != i).astype(np.uint8), cv2.DIST_L2, 5) + 2.2 * np.minimum(np.abs(h - Y[i]), 6) for i in range(1, len(Y))])
    N = np.where((m > 0) & volne, np.argmin(W, 0) + 1, 0)
    N[(Z > 0) & (m > 0)] = Z[(Z > 0) & (m > 0)]
    dvur = [i for i in range(1, len(Y)) if (N == i).any() and Y[i] - np.median(t[N == i]) < 2.2]
    N[np.isin(N, dvur)] = 0                              # nejnižší „plocha“ může být dvůr, ten k domu nepatří
    T = STRtree(np.array([LineString(q) for r in (g.exterior, *g.interiors) for q in zip(list(r.coords)[:-1], list(r.coords)[1:]) if np.hypot(q[0][0] - q[1][0], q[0][1] - q[1][1]) > 2.5] or [g.exterior], object))

    def mistne(c):
        """Směr fasády nejblíž k místu."""
        q = np.asarray(T.geometries[T.nearest(shapely.Point(c))].coords)
        return np.arctan2(*(q[-1] - q[0])[::-1])
    vysl, e = [], np.ones((5, 5), np.uint8)
    prvni = True
    for i in range(1, len(Y)):
        if not (N == i).any():
            continue
        if prvni and not dvur and prazdny:
            vysl += [dict(p=q, y=float(Y[i]), druh="plocha") for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > 8]
            prvni = False
            continue
        prvni = False
        _, L = cv2.connectedComponents((N >= i).astype(np.uint8), connectivity=4)
        for k in np.unique(L[N == i]):
            if (N[L == k] == i).sum() < 40:
                continue
            c = (L == k).astype(np.uint8)
            o = N[(cv2.dilate(c, e) > 0) & (N > 0) & (N < i)]
            pod = Y[i] - Y[o.max()] if len(o) else 9.
            for p in obrys(_jemne(c, M4), a, b, 4):
                q = max((srovnej(p, u) for u in (uh, mistne)), key=lambda f: shapely.area(shapely.intersection(f, p)) / shapely.area(shapely.union(f, p)) - .004 * len(f.exterior.coords))
                r = rez(g, q, p)
                for f in shapely.get_parts(r) if r is not None else ():
                    if f.geom_type != "Polygon" or f.area < 16 or f.buffer(-.9).area < 4 or f.area < 90 and (_plny(f) < .62 or pod < 1.2) or pod < .9 and _plny(f) < .7:
                        continue
                    vysl.append(dict(p=f, y=float(Y[i]), druh="plocha"))
    return vysl


def chyba(Q, h, m, a, b, c, d):
    """Průměrná odchylka složeného domu od měření (nejvýš 3 m na bod)."""
    M = np.full(h.shape, h[m > 0].min() - 3., np.float32)
    j, i = np.nonzero(np.ones(h.shape, bool))
    x = np.c_[X0 + (a + i + .5) * K, Z0 + (b + j + .5) * K]
    for q in sorted(Q, key=lambda q: q["y"]):
        w = maska(q["p"], a, b, c, d) > 0
        if q["druh"] == "plocha":
            M[w] = q["y"]
        else:
            y = q["y0"] + q["dy"] * tvar_strechy(q["druh"], (x - q["s"]) @ q["u"], (x - q["s"]) @ q["v"], q["L"], q["W"])
            M[w] = y.reshape(h.shape)[w]
    return float(np.minimum(np.abs(M - h), 3)[m > 0].mean())


def hmoty(h, t, g, a, b, c, d):
    """Dům z rovných a šikmých ploch: části dict(p, y, druh, …) od nejnižší hmoty; vyšší stojí na nižší."""
    m = maska(g, a, b, c, d)
    if m.sum() < 60:
        return []
    uh, kr = smer(g), 4
    M4 = maska(g, a, b, c, d, kr)
    zem = float(np.percentile(t[m > 0], 10))
    vysl, volne, jedna = [], np.ones(h.shape, bool), None
    if _plny(g) > .8:                                    # celý dům pod jednou střechou, i mírnou
        r = stan(h, g, a, b, c, d)
        if r and r[0] != "plocha" and abs(r[1]["dy"]) > .5:
            jedna = [dict(p=g, druh=r[0], y=float(r[1]["y0"] + max(r[1]["dy"], 0)), **r[1])]
            if _plny(g) > .85 and r[2] < .3 and r[2] < .55 * r[1]["rovna"]:
                return jedna
    # šikmé střechy: souvislá plocha s hladkým sklonem, proložená stanem nebo pultem
    od, sk = sklon(h)
    s = cv2.morphologyEx(((od < .16) & (sk > .24) & (sk < 1.7) & (m > 0)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) & m
    s = cv2.morphologyEx(s, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, L, st, _ = cv2.connectedComponentsWithStats(s)
    for i in range(1, n):
        if st[i, 4] < 150:
            continue
        for p in obrys(_jemne(L == i, M4), a, b, kr):
            for q in shapely.get_parts(shapely.intersection(srovnej(p, uh), g)):
                if q.geom_type != "Polygon" or q.area < 35 or _plny(q) < .8 or shapely.length(shapely.intersection(q.exterior, g.exterior.buffer(.4))) < .4 * q.length:
                    continue
                r = stan(h, q, a, b, c, d)
                if r and r[0] != "plocha" and r[2] < .42 and abs(r[1]["dy"]) > .7:
                    vysl.append(dict(p=q, druh=r[0], y=float(r[1]["y0"] + max(r[1]["dy"], 0)), **r[1]))
                    volne &= maska(q, a, b, c, d) == 0
    if vysl and sum(q["p"].area for q in vysl) > .88 * g.area:
        return vysl
    sikme = list(vysl)
    Z, V = urovne(h, m, volne)
    if len(V) < 2:
        return vysl
    pl = np.bincount(Z.ravel(), minlength=len(V))[1:]
    sk_, prev = [], None
    for i in np.argsort(V[1:]):                          # blízké výšky sloučit
        if prev is not None and V[1 + i] - prev < .75:
            sk_[-1].append(i)
        else:
            sk_.append([i])
        prev = V[1 + i]
    uz, Y = np.zeros(len(V), int), [0.]
    for q in sk_:
        uz[1 + np.array(q)] = len(Y)
        Y.append(float(np.average(V[1 + np.array(q)], weights=pl[q])))
    Z = uz[Z]
    # rozmazané hrany a drobnosti připadnou nejbližší ploše podobné výšky
    W = np.stack([cv2.distanceTransform((Z != i).astype(np.uint8), cv2.DIST_L2, 5) + 2.2 * np.minimum(np.abs(h - Y[i]), 6) for i in range(1, len(Y))])
    N = np.where((m > 0) & volne, np.argmin(W, 0) + 1, 0)
    N[(Z > 0) & (m > 0)] = Z[(Z > 0) & (m > 0)]
    dole = 1 if Y[1] - zem > 2.2 else 2                  # nejnižší „plocha“ může být dvůr, ten k domu nepatří
    zaklad = g if dole == 1 and not vysl else None
    pred = None
    for i in range(dole, len(Y)):
        if i == dole and zaklad is not None:
            vysl += [dict(p=q, y=Y[i], druh="plocha") for q in shapely.get_parts(zaklad) if q.geom_type == "Polygon" and q.area > 8]
            pred = Y[i]
            continue
        for p in obrys(_jemne(N >= i, M4), a, b, kr):
            for f in shapely.get_parts(shapely.intersection(srovnej(p, uh), g)):
                if f.geom_type != "Polygon" or f.area < 16 or f.buffer(-.9).area < 4:
                    continue
                if pred is not None and (f.area < 90 and (_plny(f) < .62 or Y[i] - pred < 1.2) or Y[i] - pred < 1.6 and _plny(f) < .7):
                    continue                             # potrubí a klimatizace, ne patro
                vysl.append(dict(p=f, y=Y[i], druh="plocha"))
        pred = Y[i]
    if jedna and g.area < 320 and vysl:                  # menší dům: jedna střecha, když měření popíše zřetelně lépe než rovné plochy
        v = cv2.erode(m, np.ones((3, 3), np.uint8))
        if chyba(jedna, h, v, a, b, c, d) < chyba(vysl, h, v, a, b, c, d) - .15:
            return jedna
    if g.area > 300 and g.geom_type == "Polygon":        # velký dům s mnoha výškami: strom úrovní, když popíše měření lépe
        Q = sikme + stupne(h, t, m, M4, g, uh, volne, a, b, not sikme)
        v = cv2.erode(m, np.ones((3, 3), np.uint8))
        if len(Q) > len(sikme) and chyba(Q, h, v, a, b, c, d) < chyba(vysl, h, v, a, b, c, d) - .04:
            return Q
    return vysl


def stan(h, g, a, b, c, d):
    """Šikmá střecha nad obdélníkem: nejlepší z plochá, pult, sedlo, valba, jehlan. Vrací (druh, parametry, odchylka)."""
    r = g.minimum_rotated_rectangle
    if r.geom_type != "Polygon":
        return None
    q = np.asarray(r.exterior.coords)[:4]
    e = [q[1] - q[0], q[2] - q[1]]
    if np.hypot(*e[0]) < np.hypot(*e[1]):
        e = e[::-1]
    L, W = np.hypot(*e[0]) / 2, np.hypot(*e[1]) / 2
    if min(L, W) < 1.5:
        return None
    u, v, s = e[0] / 2 / L, e[1] / 2 / W, q.mean(0)
    m = cv2.erode(maska(g, a, b, c, d), np.ones((3, 3), np.uint8)) > 0
    if m.sum() < 40:
        return None
    j, i = np.nonzero(m)
    x = np.c_[X0 + (a + i + .5) * K, Z0 + (b + j + .5) * K] - s
    y = h[m]
    best, rovna = None, 9.
    for k in ("plocha", "pult_u", "pult_v", "sedlo_u", "sedlo_v", "valba", "jehlan"):
        A = np.c_[np.ones(len(y)), tvar_strechy(k, x @ u, x @ v, L, W)]
        w = np.ones(len(y))
        for _ in range(8):                               # odlehlé body (komíny, stromy) skoro nic neváží
            p = np.linalg.lstsq(A * w[:, None], y * w, rcond=None)[0]
            w = 1 / (1 + ((A @ p - y) / .35) ** 2)
        o = float(np.median(np.abs(A @ p - y))) + (.0 if k == "plocha" else .05)
        if k == "plocha":
            rovna = o
        if k[:5] in ("sedlo", "valba", "jehla") and p[1] < .5:
            continue
        if best is None or o < best[2]:
            best = (k, dict(y0=float(p[0]), dy=float(p[1]), s=s, u=u, v=v, L=float(L), W=float(W), rovna=rovna), o)
    return best


def tvar_strechy(k, pu, pv, L, W):
    """Výška střechy v místních souřadnicích, 0 u okapu a 1 v hřebeni (pult −1 až 1)."""
    if k == "plocha":
        return np.zeros(np.shape(pu))
    if k == "pult_u":
        return pu / L
    if k == "pult_v":
        return pv / W
    a, b = 1 - np.abs(pv) / W, 1 - np.abs(pu) / L
    return a if k == "sedlo_u" else b if k == "sedlo_v" else np.minimum(a, b * L / W) if k == "valba" else np.minimum(a, b)


def _strany(q):
    """Rovinné díly střechy: mnohoúhelník rozříznutý v hřebeni a na nárožích."""
    k, s, u, v, L, W = q["druh"], q["s"], q["u"], q["v"], q["L"], q["W"]
    f = lambda *b: Polygon([s + u * x + v * y for x, y in b])
    D = 400.
    if k.startswith("pult"):
        return [q["p"]]
    if k == "sedlo_u":
        R = [f((-D, 0), (D, 0), (D, D), (-D, D)), f((-D, 0), (D, 0), (D, -D), (-D, -D))]
    elif k == "sedlo_v":
        R = [f((0, -D), (0, D), (D, D), (D, -D)), f((0, -D), (0, D), (-D, D), (-D, -D))]
    else:
        h = max(L - W, .01) if k == "valba" else .01     # půl délky hřebene; nároží jdou od jeho konce do rohu
        sx, sy = (1., 1.) if k == "valba" else (L / W, 1.)
        n = 60.
        R = [f((-h, 0), (h, 0), (h + sx * n, sy * n), (-h - sx * n, sy * n)), f((-h, 0), (h, 0), (h + sx * n, -sy * n), (-h - sx * n, -sy * n)),
             f((h, 0), (h + sx * n, sy * n), (h + sx * n, -sy * n)), f((-h, 0), (-h - sx * n, sy * n), (-h - sx * n, -sy * n))]
    return [g for r in R for g in shapely.get_parts(shapely.intersection(q["p"], r)) if g.geom_type == "Polygon" and g.area > .05]


def teleso(q):
    """Část domu → trojúhelníky (x, y, z): stěny od země a střecha."""
    from zastavba import hranol
    dno = q.get("dno", q["zem"] - 1.2)                   # nástavba stojí na střeše
    if q["druh"] == "plocha":
        return hranol(shapely.geometry.polygon.orient(q["p"]), dno, q["y"])

    def vys(c):
        x = np.asarray(c)[:, :2] - q["s"]
        return q["y0"] + q["dy"] * tvar_strechy(q["druh"], x @ q["u"], x @ q["v"], q["L"], q["W"])
    T = []
    S = _strany(q)
    for g in S:                                          # střecha po rovinných dílech
        for t in shapely.get_parts(shapely.constrained_delaunay_triangles(g)):
            c = np.asarray(t.exterior.coords)[:3]
            y = vys(c)
            T.append(np.c_[c[:, 0], y, c[:, 1]])
    B = shapely.points(np.concatenate([np.asarray(g.exterior.coords)[:-1] for g in S]))
    o = shapely.geometry.polygon.orient(q["p"])
    for r in (o.exterior, *o.interiors):                 # stěny; horní hrana se láme v hřebeni
        c = np.asarray(r.coords)
        for a, b in zip(c[:-1], c[1:]):
            l = np.hypot(*(b - a))
            if l < .02:
                continue
            u = shapely.LineString([a, b])
            w = np.unique(np.r_[0., 1., np.clip(shapely.line_locate_point(u, B[shapely.distance(u, B) < 1e-3]) / l, 0, 1)].round(5))
            for f0, f1 in zip(w[:-1], w[1:]):
                e, f = a + (b - a) * f0, a + (b - a) * f1
                ye, yf = vys([e, f])
                T.append([[e[0], dno, e[1]], [f[0], dno, f[1]], [f[0], yf, f[1]]])
                T.append([[e[0], dno, e[1]], [f[0], yf, f[1]], [e[0], ye, e[1]]])
    return np.array(T, float)
