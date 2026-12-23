"""Domy v dnešní podobě tam, kde 3D model města zastaral: tvar podle výškového modelu povrchu.

Model města má u části domů stav před přestavbou (podnož bez věží, dům s jinou výškou) a drží i zbourané haly. Každý dům se proto porovná
s měřením povrchu. Nesedí-li na víc než čtvrtině půdorysu, složí se znovu: rovné plochy střechy se najdou v měření, obrys se srovná
do hlavních směrů domu a hmoty se postaví na sebe (podnož, křídla, věž); šikmá střecha se proloží stanem, pultem nebo jehlanem.
Výstup domy_dnes.pkl: pryc (id z modelu města, které neplatí), zbourano (půdorysy bez domu), casti [dict(p, y, druh, id, …)].
"""
import ctypes
import os
import subprocess
import sys
import tempfile

import cv2
import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import Polygon

from budovy0 import nacti, pudorys
from spolecne import DATA, O, OUT, X0, X1, Z0, Z1, uloz, vystup

HRANICE = 1240
NAVIC = ((494, 454),)                         # střechy mimo mapu, které jsou i na snímku; ostatní byly haldy a filmové kulisy (prohlédnuto 2026-12-23)
MLADE = {(812, -976): 4.6, (-1191, -522): 3.2, (797, -437): 3., (-949, -467): 2.8}   # domy mladší než měření povrchu: výška od oka ze snímku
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
    """Obrys z mřížky → rovné hrany: přichytí je do hlavních směrů domu a krátké schody mezi nimi zruší."""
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
        r = (t - uh + np.pi / 4) % (np.pi / 2) - np.pi / 4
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


def hmoty(h, t, g, a, b, c, d):
    """Dům z rovných a šikmých ploch: části dict(p, y, druh, …) od nejnižší hmoty; vyšší stojí na nižší."""
    m = maska(g, a, b, c, d)
    if m.sum() < 60:
        return []
    uh, kr = smer(g), 4
    M4 = maska(g, a, b, c, d, kr)
    zem = float(np.percentile(t[m > 0], 10))
    vysl, volne = [], np.ones(h.shape, bool)
    if _plny(g) > .85:                                   # celý dům pod jednou střechou, i mírnou
        r = stan(h, g, a, b, c, d)
        if r and r[0] != "plocha" and r[2] < .3 and abs(r[1]["dy"]) > .5 and r[2] < .55 * r[1]["rovna"]:
            return [dict(p=g, druh=r[0], y=float(r[1]["y0"] + max(r[1]["dy"], 0)), **r[1])]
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
    dno = q["zem"] - 1.2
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


def rozsir(g, H, T, cizi):
    """Dům větší než v mapě: rovná plocha, která na půdorys ve stejné výšce plynule navazuje a není to jiný dům."""
    a, b, c, d = okno(g, 40)
    h, t = H[b:d, a:c], T[b:d, a:c]
    m = maska(g, a, b, c, d) > 0
    od, sk = sklon(h)
    v = h[m & (h - t > 2.6)]
    if len(v) < 200:
        return g
    q, e = np.histogram(v, np.arange(v.min(), v.max() + .8, .4))
    q = np.convolve(q, [1, 1, 1], "same")
    y = e[np.argmax(q)] + .2                             # výška největší rovné plochy domu
    if q.max() < .3 * m.sum():
        return g
    r = ((np.abs(h - y) < .7) & (od < .14) & (h - t > 2.4)).astype(np.uint8)
    for q in cizi:
        r[maska(q.buffer(.6), a, b, c, d) > 0] = 0
    r = cv2.morphologyEx(r | (m & (np.abs(h - y) < 1.6)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    _, L = cv2.connectedComponents(r)
    k = np.bincount(L[m & (r > 0)], minlength=1)
    if len(k) < 2:
        return g
    r = (L == np.argmax(k[1:]) + 1).astype(np.uint8)
    if (r & ~m).sum() / 4 < 40 or r.sum() / 4 > 2.6 * g.area:
        return g
    r = cv2.morphologyEx(cv2.dilate(r, np.ones((3, 3), np.uint8)), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    q = [srovnej(p, smer(g), kratka=2.5) for p in obrys(cv2.resize(r, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), a, b)]
    q = max(q, key=lambda p: p.area) if q else g
    if _plny(q.buffer(3, join_style="mitre").buffer(-3, join_style="mitre")) > .8:
        q = q.minimum_rotated_rectangle                  # hala: zuby v obrysu jsou od věcí na střeše
    q = shapely.union(q, g).buffer(.3, join_style="mitre").buffer(-.3, join_style="mitre")
    return max(shapely.get_parts(q), key=lambda p: p.area)


def domy_osm():
    """Domy v OSM (prosinec 2026) jako strom mnohoúhelníků: kde je dům v čerstvé mapě, tam hrbolatý povrch nejsou stromy."""
    sys.path.insert(0, "/home/claude/barrandov/gen")
    import geo
    N, W, _ = geo.osm()
    G = []
    for i, (u, t) in W.items():
        if t.get("building") and t["building"] not in ("no", "roof", "carport") and u[0] == u[-1] and len(u) > 3:
            q = geo.pts(N, W[i])
            G.append(Polygon(np.c_[q[:, 0], -q[:, 1]]).buffer(0))
    return STRtree(np.array(G, object))


def porost(d, m, p, osm):
    """Je celá plocha hrbolatá jako koruny stromů? Posuzuje se dva metry od okraje, u malých staveb se nepozná."""
    v = cv2.erode(m.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    if v.sum() <= 40 or (d[v] > .25).mean() <= .6:
        return False
    j = osm.query(p, predicate="intersects")
    return not len(j) or shapely.area(shapely.intersection(osm.geometries[j], p)).sum() < .3 * p.area


def tela():
    """Tělesa pro budovy.py ve tvaru modelu města: {id: trojúhelníky v UTM}, {id: vlastnosti} a id, která z modelu města vypadnou."""
    if not os.path.exists(OUT + "domy_dnes.pkl"):
        return {}, {}, []
    D = vystup("domy_dnes.pkl")
    B, A = {}, {}
    vrch = {}
    for q in D["casti"]:
        vrch[q["zdroj"]] = max(vrch.get(q["zdroj"], 0), q["y"] - q["zem"])
    for i, q in enumerate(D["casti"]):
        t = teleso(q)
        k = 800000 + i
        B[k] = np.stack([t[..., 0] + O[0], O[1] - t[..., 2], t[..., 1] + 300], -1)
        v = q["y"] - q["zem"]
        n = max(1, round(v / 3.05)) if v > 7 or q["p"].area < 240 else 1
        A[k] = [(dict(KOD_label="rodinné domy" if q["p"].area < 260 and v < 10 else "bytové domy" if v > 9.5 else "obchodní zařízení" if q["p"].area > 140 else "ostatní",
                      POCET_PODLAZI=n, NOVA_BUDOVA=1), [])]
        c = vrch[q["zdroj"]]
        if c > 6:                                        # hmoty jednoho domu mají stropy ve stejných rovinách
            A[k][0][0].update(VYSKA_PATRA=float(np.clip((c - .5) / max(1, round((c - .5) / 3.05)), 2.85, 3.3)), PODLAHA=q["zem"] + .15)
    return B, A, D["pryc"]


def z_mapy(H, T, drs, vracene, B2, casti, pozdeji, osm):
    """Domy z čerstvé mapy, které po vyřazení starých tvarů nestojí nikde: obrys z mapy, hmoty a výšky z měření.
    Dům mladší než měření povrchu dostane výšku z tabulky MLADE."""
    from zastavba import NE, blizko
    V = [pudorys(np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1)) for q in vracene]
    J = STRtree(np.array([shapely.make_valid(g) for g in B2 + V + [q["p"] for q in casti] + list(shapely.get_parts(pozdeji))], object))
    out, bez = [], 0
    for g in osm.geometries:
        c = g.centroid
        if g.geom_type != "Polygon" or g.area < 38 or not (X0 + 6 < c.x < HRANICE and Z0 + 6 < c.y < Z1 - 6) or blizko(NE, c):
            continue
        j = J.query(g, predicate="intersects")
        q = shapely.difference(g, shapely.union_all(J.geometries[j]).buffer(.3, join_style="mitre")) if len(j) else g
        q = max(shapely.get_parts(q), key=lambda p: p.area, default=q)
        q = max(shapely.get_parts(q.buffer(-1.2, join_style="mitre").buffer(1.2, join_style="mitre")), key=lambda p: p.area, default=q)
        if q.geom_type != "Polygon" or q.area < max(30, .55 * g.area):
            continue
        a, b, c, d = okno(q)
        m = cv2.erode(maska(q, a, b, c, d), np.ones((3, 3), np.uint8)) > 0
        if m.sum() < 30:
            continue
        h, t = H[b:d, a:c], T[b:d, a:c]
        y0 = float(np.percentile(t[m], 10))
        stoji = (h[m] - t[m] > 2.).mean() > .6
        Q = [e for e in hmoty(h, t, q, a, b, c, d) if e["y"] - y0 > 1.9] if stoji else []
        if stoji and not Q:
            Q = [dict(p=q, y=float(np.percentile(h[m], 60)), druh="plocha")]
        if not Q:                                        # mapa má i bazény, terasy a zbourané domy: bez výšky jen to, co je vidět na snímku
            r = blizko(MLADE, g.centroid)
            bez += r is None
            Q = [dict(p=q, y=y0 + MLADE[r], druh="plocha")] if r else []
        out += [dict(e, zdroj=-1000 - len(out), zem=y0, patro=i) for i, e in enumerate(Q)]
    print("domů z mapy navíc: částí", len(out), "%.0f m2" % sum(e["p"].area for e in out), "bez výšky (bazény, terasy, zbourané)", bez)
    return out


def main():
    H, T = povrch()
    drs, _ = sklon(H, 7)
    f = rasterizuj()
    osm = domy_osm()
    B, _ = nacti("bud3d.pkl")
    S0 = vystup("plochy0.pkl")
    P0 = [p for k, _, p in S0 if k == "dum"]
    pozdeji = shapely.union_all(np.array([q["p"].buffer(1) for q in vystup("nove_domy.pkl")], object))
    pryc, zbour, zmen, zmen_id = [], [], [], []
    for k, q in B.items():
        t = np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1)
        c = t.reshape(-1, 3)
        if c[:, 0].min() < X0 + 4 or c[:, 0].max() > HRANICE + 60 or c[:, 2].min() < Z0 + 4 or c[:, 2].max() > Z1 - 4:
            continue
        p = pudorys(t)
        if p.is_empty or p.area < 20:
            continue
        a, b, c_, d = okno(p, 3)
        M = np.full((d - b, c_ - a), -999, np.float32)
        f(np.ascontiguousarray(t.reshape(-1, 9).astype(np.float32)), len(t), M, c_ - a, d - b, X0 + a * K, Z0 + b * K, K)
        vn = cv2.erode((M > -900).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        if vn.sum() < 30:
            continue
        h, z = H[b:d, a:c_][vn], T[b:d, a:c_][vn]
        r = np.abs(h - M[vn])
        les = porost(drs[b:d, a:c_], M > -900, p, osm)
        if (h - z < 1.3).mean() > .8 or les and (r < 1).mean() < .3:   # na místě domu je dnes zem nebo stromy
            pryc.append(k)
            zbour.append(p)
        elif (r > 1.5).mean() > .25 and (r > 1.5).sum() / 4 > 40 and not les:
            pryc.append(k)
            zmen.append(p)
            zmen_id.append(k)
    print("zbourané", len(zbour), "%.0f m2" % sum(p.area for p in zbour), "jiný tvar", len(zmen), "%.0f m2" % sum(p.area for p in zmen))
    s_ = set(pryc)
    B2 = np.array([pudorys(np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1)) for k, q in B.items() if k not in s_], object)
    tb, tp = STRtree(B2), STRtree(np.array(P0, object))
    casti, dnes_zem, kolik = [], [], {}
    zm = shapely.union_all(np.array(zmen, object)).buffer(.6)
    kusy = []
    for n, p in enumerate(P0):
        x, z = p.centroid.x, p.centroid.y
        if p.area < 25 or not (X0 + 6 < x < HRANICE + 60 and Z0 + 6 < z < Z1 - 6) or shapely.area(shapely.intersection(p, pozdeji)) > .3 * p.area:
            continue
        j = tb.query(p, predicate="intersects")
        if len(j) and shapely.area(shapely.intersection(B2[j], p)).sum() > .3 * p.area:
            q = shapely.intersection(shapely.difference(p, shapely.union_all(B2[j]).buffer(.15)), zm)   # vedle platného modelu jen vyměněný díl
            kusy += [(n, g) for g in shapely.get_parts(q) if g.geom_type == "Polygon" and g.area > 40 and g.buffer(-1.5).area > 6]
            continue
        kusy.append((n, p))
    for n, p in kusy:
        a, b, c, d = okno(p)
        m = cv2.erode(maska(p, a, b, c, d), np.ones((3, 3), np.uint8)) > 0
        if m.sum() < 30:
            continue
        h, t = H[b:d, a:c], T[b:d, a:c]
        if (h[m] - t[m] < 1.3).mean() > .8 or porost(drs[b:d, a:c], m, p, osm):
            dnes_zem.append(p)
            continue
        g = p
        if p.area > 90:
            g = rozsir(p, H, T, [P0[i] for i in tp.query(p.buffer(20)) if i != n] + [B2[i] for i in tb.query(p.buffer(20))])
            if g.area > p.area + 30:
                kolik["rozšířené"] = kolik.get("rozšířené", 0) + 1
                a, b, c, d = okno(g)
                h, t = H[b:d, a:c], T[b:d, a:c]
                m = cv2.erode(maska(g, a, b, c, d), np.ones((3, 3), np.uint8)) > 0
        y0 = float(np.percentile(t[m], 10))
        Q = hmoty(h, t, g, a, b, c, d) or [dict(p=g, y=float(np.percentile(h[m], 70)), druh="plocha")]
        nad = lambda q: float(np.median((h - t)[maska(q["p"], a, b, c, d) > 0])) if q["p"].area > 6 else 0.
        Q = [q for q in Q if q["y"] - y0 > 1.9 and nad(q) > 1.7]
        for i, q in enumerate(Q):
            casti.append(dict(q, zdroj=n, zem=y0, patro=i))
        k = (len(Q), "šikmé" if any(q["druh"] != "plocha" for q in Q) else "")
        kolik[k] = kolik.get(k, 0) + 1
    C = shapely.union_all(np.array([q["p"] for q in casti], object), grid_size=.01)
    vrat = []
    for k, p in zip(zmen_id, zmen):
        q = shapely.difference(p, C.buffer(.5))
        if q.area > .4 * p.area:
            a, b, c, d = okno(p)
            m = maska(q, a, b, c, d) > 0
            if m.any() and np.median((H - T)[b:d, a:c][m]) > 1.8:   # nepokrytý zbytek opravdu stojí
                vrat.append(k)
    pryc = [k for k in pryc if k not in vrat]
    print("ponecháno z modelu města", len(vrat))
    # rovné střechy, které mapa jako dům nemá (teren_dnes.py): haly, sklady, filmové kulisy
    D = np.load(OUT + "domy_navic.npy") if os.path.exists(OUT + "domy_navic.npy") else np.zeros(H.shape, np.uint8)
    D = cv2.morphologyEx(D, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    nv, L, st, _ = cv2.connectedComponentsWithStats(D)
    G = STRtree(np.array([q["p"] for q in casti] + P0 + list(B2) + [pozdeji], object))
    navic = 0
    for i in range(1, nv):
        x, y, w, h_, n = st[i]
        if n < 240 or not any(abs(X0 + (x + w / 2) * K - u) < 14 and abs(Z0 + (y + h_ / 2) * K - v) < 14 for u, v in NAVIC):
            continue
        a, b, c, d = max(x - 6, 0), max(y - 6, 0), min(x + w + 6, D.shape[1]), min(y + h_ + 6, D.shape[0])
        r = cv2.morphologyEx(cv2.dilate((L[b:d, a:c] == i).astype(np.uint8), np.ones((3, 3), np.uint8)), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        for p in obrys(cv2.resize(r, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), a, b):
            q = p.buffer(-3.3).buffer(3.3).minimum_rotated_rectangle
            j = G.query(q, predicate="intersects")
            if len(j):
                q = shapely.difference(q, shapely.union_all(G.geometries[j]).buffer(.3))
                q = max(shapely.get_parts(q), key=lambda g: g.area, default=q)
            if q.geom_type != "Polygon" or q.area < 60 or _plny(q) < .55:
                continue
            m = maska(q, a, b, c, d) > 0
            if m.sum() < 100:
                continue
            y1, y0 = float(np.median(H[b:d, a:c][m])), float(np.percentile(T[b:d, a:c][m], 10))
            if y1 - y0 < 2.3:
                continue
            navic += 1
            casti.append(dict(p=q, y=y1, druh="plocha", zdroj=-navic, zem=y0, patro=0))
    print("domů mimo mapu", navic)
    print("složeno z hmot", kolik, "částí", len(casti), "půdorysů bez domu", len(dnes_zem), "%.0f m2" % sum(p.area for p in dnes_zem))
    casti += z_mapy(H, T, drs, [B[k] for k in vrat], list(B2), casti, pozdeji, osm)
    # kde dům už nestojí, je na zemi to, co ukazuje snímek
    zem = {id(p) for p in dnes_zem}
    for i, (k, kod, p) in enumerate(S0):
        if k == "dum" and id(p) in zem:
            S0[i] = (povrch_misto_domu(p), kod, p)
    uloz("plochy0.pkl", S0)
    uloz("domy_dnes.pkl", dict(pryc=pryc, zbourano=zbour + dnes_zem, casti=casti))


def povrch_misto_domu(p):
    """Zeleň, nebo zpevněná plocha na místě zbouraného domu podle barvy leteckého snímku."""
    from znaceni5 import orto5
    c = p.representative_point()
    r = min(max(np.sqrt(p.area) / 3, 2.), 8.)
    im = orto5(c.x - r, c.y - r, int(r * 40)).reshape(-1, 3).astype(float)
    im = im[im.sum(1) > 30]
    if not len(im):
        return "trava"
    b, g, r_ = np.median(im, 0)
    return "trava" if g > b * 1.10 or r_ > b * 1.22 else "zpevnena"


if __name__ == "__main__":
    sys.exit(main())
