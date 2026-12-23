"""Poslední kontrola nátěru proti snímku 5 cm: šipky, které první hledání minulo, hroty šipek na parkovištích, falešné zbytky a čáry stání bez důkazu.

Sonda náhodných pohledů (23. 12.) ukázala na dvoře osamělý bílý oblouk: na snímku je to šipka výjezdu, které chyběl hrot. Z 96 osamělých
zbytků nátěru bylo 62 kapot, víček popelnic a mezer mezi auty.
"""
import json
from multiprocessing import Pool

import cv2
import numpy as np
import shapely
from shapely import STRtree

import sipky as SP
import znaceni5 as Z5

VYCHOD, SEVER, PX = 1236., -1429., 20                    # za tímto okrajem snímek 5 cm není
SIT = "/home/claude/barrandov/web/data/site.json"


def osa(p):
    """Delší osa kusu: (střed, směr, délka, šířka)."""
    r = p.minimum_rotated_rectangle
    if r.geom_type != "Polygon":
        return None
    q = np.asarray(r.exterior.coords)
    a, b = q[1] - q[0], q[2] - q[1]
    if np.hypot(*a) < np.hypot(*b):
        a, b = b, a
    return q[:4].mean(0), a / np.hypot(*a), float(np.hypot(*a)), float(np.hypot(*b))


def obraz(x0, z0, n):
    return Z5.orto5(x0, z0, n)


def obtah(p, x0, z0):
    return [((np.asarray(g.exterior.coords) - [x0, z0]) * PX).round().astype(np.int32) for g in shapely.get_parts(p) if g.geom_type == "Polygon"]


def osamele(Z, dal):
    """Bílé kusy, které do vzdálenosti dal nemají žádný jiný nátěr."""
    P = np.array([z[1] for z in Z], object)
    a, b = STRtree(P).query(P, predicate="dwithin", distance=dal)
    n = np.bincount(a[a != b], minlength=len(P))
    c = shapely.get_coordinates(shapely.centroid(P))
    return P, (n == 0) & np.array([z[0] == "bila" for z in Z]) & (c[:, 0] < VYCHOD) & (c[:, 1] > SEVER)


def sipky2(Z):
    """Druhé kolo hledání šipek z hotových čar a zbytků: šikmá spojnice ocasu s hrotem i samotný hrot šipky vlevo a vpravo."""
    P, sam = osamele(Z, .9)
    E = [np.array([(q[0], -q[1]) for q in e[7]]) for e in json.load(open(SIT, encoding="utf-8"))["edges"]]
    U = [(a, b) for e in E for a, b in zip(e[:-1], e[1:]) if np.hypot(*(b - a)) > .5]
    T = STRtree(shapely.linestrings(np.array(U)))
    D = {}
    for i in np.flatnonzero(sam & (shapely.area(P) < 1.7) & (shapely.area(P) > .1)):
        o = osa(P[i])
        if o is None or not 1.2 < o[2] < 6.2:
            continue
        c, e, _, _ = o
        a, b = U[T.nearest(shapely.Point(c))]
        s = [np.arctan2(e[1], e[0]) + np.radians(u) for u in (-8, -4, 0, 4, 8)] + [np.arctan2(*(b - a)[::-1]) + np.radians(u) for u in (-3, 0, 3)]
        k = tuple(np.round(c / 128).astype(int) * 128)
        D.setdefault(k, []).extend((np.array([c - [np.cos(u), np.sin(u)], c + [np.cos(u), np.sin(u)]]), 2.) for u in s)
    with Pool(2) as p:
        O = sorted((o for q in p.imap_unordered(SP.jedna, list(D.items()), chunksize=2) for o in q), key=lambda o: -o[5])
    out = []
    for o in O:
        g = SP.polygon(*o[:5])
        if shoda(g) < .60:
            continue
        if not any(abs(o[0] - q[0]) < 8 and abs(o[1] - q[1]) < 8 and g.distance(q[6]) < .6 for q in out):
            out.append((*o, g))
    return out


def bila(I, p, x0, z0):
    """Maska nátěru ve výřezu: světlejší než okolí aspoň o polovinu rozdílu kusu p proti jeho okolí."""
    g = cv2.GaussianBlur(cv2.cvtColor(I, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), .7)
    m = np.zeros(g.shape, np.uint8)
    cv2.fillPoly(m, obtah(p, x0, z0), 1)
    o = cv2.dilate(m, np.ones((15, 15), np.uint8)) - cv2.dilate(m, np.ones((7, 7), np.uint8))
    if m.sum() < 8 or o.sum() < 20:
        return None, 0.
    a, b = float(np.median(g[m > 0])), float(np.median(g[o > 0]))
    return (g > (a + b) / 2).astype(np.uint8), a - b


def shoda(p):
    """Průnik ku sjednocení obrysu se světlou skvrnou na snímku: čárka vydávaná za šipku má pod polovinu."""
    a = np.array(p.bounds) - [.6, .6, -.6, -.6]
    n = int(max(a[2] - a[0], a[3] - a[1]) * PX) + 1
    W, h = bila(obraz(a[0], a[1], n), p, a[0], a[1])
    if W is None or h < 8:
        return 0.
    m, k = np.zeros(W.shape, np.uint8), np.zeros(W.shape, np.uint8)
    cv2.fillPoly(m, obtah(p, a[0], a[1]), 1)
    cv2.fillPoly(k, obtah(p.buffer(.4), a[0], a[1]), 1)
    W = W & k
    return float((W & m).sum() / max((W | m).sum(), 1))


def hrot(p):
    """Trojúhelníkový hrot na konci osamělé čáry nebo None."""
    o = osa(p)
    if o is None or not 2.2 < o[2] < 7 or o[3] > 1.3 or p.area / o[2] > .32:
        return None
    a = np.array(p.bounds) + [-1.6, -1.6, 1.6, 1.6]
    n = int(max(a[2] - a[0], a[3] - a[1]) * PX) + 1
    W, h = bila(obraz(a[0], a[1], n), p, a[0], a[1])
    if W is None or h < 12:
        return None
    sir = 2 * p.area / max(p.length, .1)                 # šířka dříku
    k = int(max(sir * 1.7, .26) * PX) | 1
    H = cv2.morphologyEx(W, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    dt = cv2.distanceTransform(W, cv2.DIST_L2, 5)
    u = ((o[0] + np.linspace(-.3, .3, 21)[:, None] * o[1] * o[2] - a[:2]) * PX).round().astype(int)
    drik = max(float(np.median(dt[u[:, 1], u[:, 0]])), 1.)
    m, I, st, c = cv2.connectedComponentsWithStats(H, connectivity=8)
    q = np.asarray(p.simplify(.05).exterior.coords)
    x, y = (q - q.mean(0)) @ o[1], None
    konce = q[[x.argmin(), x.argmax()]]
    for i in range(1, m):
        s = st[i, 4] / PX ** 2
        t = a[:2] + (c[i] + .5) / PX
        y = np.hypot(*(konce - t).T).min()
        if not .10 < s < 1.1 or y > .85 or p.distance(shapely.Point(t)) > .5 or dt[I == i].max() < max(2.1 * drik, 4.2):
            continue
        b = np.argwhere(I == i)[:, ::-1].astype(np.float32)
        S, tr = cv2.minEnclosingTriangle(b.reshape(-1, 1, 2))
        if tr is None or st[i, 4] / max(S, 1) < .60:
            continue
        tr = a[:2] + (tr.reshape(3, 2) + .5) / PX
        d = np.sort([np.hypot(*(tr[u] - tr[(u + 1) % 3])) for u in range(3)])
        tr = shapely.Polygon(tr).buffer(0)
        if d[2] < 2.3 and d[0] > .35 and shoda(shapely.union_all([p, tr])) > .55:
            return tr
    return None


def okoli(P, T, i):
    """Nestejnorodost okolí kusu: (rozpětí jasu lomeno medián, podíl červené). Pravý nátěr leží uprostřed stejnoměrné vozovky."""
    p = P[i]
    a = p.bounds
    x0, z0 = a[0] - .6, a[1] - .6
    n = int(max(a[2] - a[0], a[3] - a[1]) * PX + 1.2 * PX) + 1
    g = cv2.cvtColor(obraz(x0, z0, n), cv2.COLOR_BGR2GRAY)
    m, j = np.zeros((n, n), np.uint8), np.zeros((n, n), np.uint8)
    cv2.fillPoly(m, obtah(p, x0, z0), 1)
    for k in T.query(shapely.box(*a).buffer(.6)):
        if k != i:
            cv2.fillPoly(j, obtah(P[k], x0, z0), 1)
    o = cv2.dilate(m, np.ones((13, 13), np.uint8)) - cv2.dilate(m, np.ones((5, 5), np.uint8))
    o[cv2.dilate(j, np.ones((5, 5), np.uint8)) > 0] = 0
    if o.sum() < 30:
        return 0.
    s = np.percentile(g[o > 0], (8, 50, 92))
    return float((s[2] - s[0]) / max(s[1], 20))


def zbytky(Z, lampy):
    """Osamělé zbytky nátěru, které nátěrem nejsou: kapoty, víka popelnic, mezery mezi auty, hlavy lamp."""
    P, sam = osamele(Z, 1.3)
    T, L = STRtree(P), STRtree(shapely.points(lampy))
    pryc = set()
    for i in np.flatnonzero(sam):
        if len(Z[i]) < 3 or Z[i][2] != "zbytek":
            continue
        r = okoli(P, T, i)
        if r > .40 or r > .13 and P[i].area < .5 and len(L.query(P[i], predicate="dwithin", distance=3.2)):
            pryc.add(i)
    return [z for i, z in enumerate(Z) if i not in pryc], len(pryc)


def cista(Z, lampy):
    """Šipky, hroty a zbytky v jednom průchodu."""
    N = sipky2(Z)
    if N:
        S = [n[6] for n in N]
        T = STRtree(np.array(S, object))
        P = np.array([z[1] for z in Z], object)
        a = np.array([shapely.intersection(shapely.union_all([S[j].buffer(.35) for j in T.query(p, predicate="dwithin", distance=.35)]), p).area if len(T.query(p, predicate="dwithin", distance=.35)) else 0. for p in P])
        Z = [z for z, k in zip(Z, a > .45 * shapely.area(P)) if not k] + [("bila", s, "sipka") for s in S]
    P, sam = osamele(Z, 1.)
    h = 0
    for i in np.flatnonzero(sam):
        if len(Z[i]) == 2:
            t = hrot(P[i])
            if t is not None:
                h += 1
                Z[i] = ("bila", shapely.union_all([P[i], t]).buffer(.01).buffer(-.01), "sipka")
    Z, n = zbytky(Z, lampy)
    print("šipek z druhého kola", len(N), "hrotů na parkovištích", h, "falešných zbytků pryč", n, flush=True)
    return Z


ST = np.linspace(-2.25, 2.25, 46)
PRIC = np.array([-.55, -.45, -.35, -.05, 0, .05, .35, .45, .55])


def dukaz(c, e, L):
    """Je čára stání na snímku vidět? ("vidim", posun, natočení) / ("neni", …) = holá zem bez čáry / ("zakryto", …)."""
    if c[0] > VYCHOD or c[1] < SEVER:
        return "zakryto", 0., 0.
    n = np.array([-e[1], e[0]])
    m = 4.
    I = cv2.GaussianBlur(cv2.cvtColor(obraz(c[0] - m, c[1] - m, 160), cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), .7)
    st = ST[np.abs(ST) < L / 2 - .05]
    nej, hola = (-1., 0., 0., 0.), 0.
    for u in np.radians((-4, -2, 0, 2, 4)):
        d = e * np.cos(u) + n * np.sin(u)
        k = np.array([-d[1], d[0]])
        for t in np.arange(-.5, .51, .05):
            X = (st[:, None, None] * d + (PRIC + t)[None, :, None] * k + m) * PX - .5
            v = cv2.remap(I, X[..., 0].astype(np.float32), X[..., 1].astype(np.float32), cv2.INTER_LINEAR)
            s, l, r = v[:, 3:6].mean(1), v[:, :3].mean(1), v[:, 6:].mean(1)
            j = max(float(np.median(v)), 20.)
            h = np.minimum(s - l, s - r) / j
            ok = (h > .045) & (np.abs(l - r) < .22 * j)
            if ok.mean() > nej[0]:
                nej = float(ok.mean()), t, float(u), float(np.median(h[ok])) if ok.any() else 0.
            if u == 0:
                hola = max(hola, float(((v.max(1) - v.min(1)) < .13 * j).mean()))
    if nej[0] > .74 and nej[3] > .06:
        return "vidim", nej[1], nej[2]
    return ("neni" if hola > .7 and nej[0] < .5 else "zakryto"), 0., 0.
