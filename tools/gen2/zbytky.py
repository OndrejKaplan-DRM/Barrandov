"""Nátěr, který nevysvětlila žádná čára, přechod ani šipka: symboly vozíčku a kola, nápisy, zbytky šraf.

python3 zbytky.py [x,z]  (bez argumentu celá oblast ve dvou procesech)

Co je na vozovce světlejší než asfalt na jarním snímku (5 cm, 2025) i na letním (10 cm, 2024), není auto ani odlesk, ale barva. Obrys se vezme přímo
ze snímku: pravidelné kusy jako obdélník, ostatní jako mnohoúhelník. Vstup znaceni.pkl a plochy.pkl, výstup zbytky.pkl [(barva, polygon)].
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
import shapely
from shapely import STRtree

import dopravni_hriste as DH
import znaceni5 as Z5
from spolecne import DATA, OUT, uloz, vystup

SIT = "/home/claude/barrandov/web/data/site.json"
HR = shapely.Polygon(DH.cary([DH.HRISTE])[0]).buffer(1.)   # na dětském hřišti je nátěr drobný a čistý: bere se všechno

DOSAH = (-1843., -1228., 1238., 1228.)                   # kde jsou oba snímky
DIL, OKRAJ, PX = 1024, 64, 20
VOZIK = ((-693.4, 672.9), (-675.4, 670.8))               # dva zřetelné symboly vozíčku na snímku: vzor pro hledání ostatních (rameno míří k východu)


class Leto:
    """Letní snímek 10 cm po dlaždicích, převzorkovaný na 5 cm."""

    def __init__(self):
        self.d = {}

    def __call__(self, x0, z0, n):
        m = n // 2 + 2
        a0, b0 = int(np.floor((x0 + 1843.2) * 10)), int(np.floor((z0 + 1228.8) * 10))
        o = np.zeros((m, m), np.uint8)
        for i in range(a0 // 2048, (a0 + m - 1) // 2048 + 1):
            for j in range(b0 // 2048, (b0 + m - 1) // 2048 + 1):
                if (i, j) not in self.d:
                    if len(self.d) > 8:
                        self.d.pop(next(iter(self.d)))
                    self.d[i, j] = cv2.imread(DATA + "orto10/l_%d_%d.jpg" % (i, j), 0)
                im = self.d[i, j]
                if im is None:
                    continue
                u0, u1, v0, v1 = max(a0, i * 2048), min(a0 + m, i * 2048 + 2048), max(b0, j * 2048), min(b0 + m, j * 2048 + 2048)
                if u1 > u0 and v1 > v0:
                    o[v0 - b0:v1 - b0, u0 - a0:u1 - a0] = im[v0 - j * 2048:v1 - j * 2048, u0 - i * 2048:u1 - i * 2048]
        M = np.float32([[2, 0, -((x0 + 1843.2) * 10 - a0) * 2], [0, 2, -((z0 + 1228.8) * 10 - b0) * 2]])
        return cv2.warpAffine(o, M, (n, n), flags=cv2.INTER_LINEAR)


def maska(P, x0, z0, n, vnitrky=True, f=PX):
    m = np.zeros((n, n), np.uint8)
    for p in P:
        for g in shapely.get_parts(p):
            if g.geom_type != "Polygon":
                continue
            cv2.fillPoly(m, [np.round((np.array(g.exterior.coords) - [x0, z0]) * f).astype(np.int32)], 1)
            if vnitrky:
                for r in g.interiors:
                    cv2.fillPoly(m, [np.round((np.array(r.coords) - [x0, z0]) * f).astype(np.int32)], 0)
    return m


def obrys(g, med, k, x0, z0, prah):
    """Polygony jednoho kusu z trojnásobně zvětšeného výřezu; k = pravoúhelník kusu v pixelech."""
    a, b, w, h = k
    a, b, w, h = a - 3, b - 3, w + 6, h + 6
    v = cv2.resize(g[b:b + h, a:a + w].astype(np.float32) - med[b:b + h, a:a + w], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    v = cv2.GaussianBlur(v, (0, 0), 1.2)
    C, H = cv2.findContours((v > max(prah, .5 * np.percentile(v, 97))).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    o = []
    s = lambda c: (c[:, 0] + .5) / 3 / PX + [x0 + a / PX, z0 + b / PX]
    for i, c in enumerate(C):
        if H[0][i][3] >= 0 or len(c) < 8:
            continue
        S = cv2.contourArea(c) / (3 * PX) ** 2
        (cx, cy), (l, m), u = cv2.minAreaRect(c)
        R = l * m / (3 * PX) ** 2
        if S < .02 or min(l, m) / 3 / PX < .05:
            continue
        if S / max(R, 1e-6) > .80:
            o.append(shapely.Polygon((np.array(cv2.boxPoints(((cx, cy), (l, m), u))) + .5) / 3 / PX + [x0 + a / PX, z0 + b / PX]))
            continue
        d = [s(C[j]) for j in range(len(C)) if H[0][j][3] == i and cv2.contourArea(C[j]) / (3 * PX) ** 2 > .012]
        o += [q for q in shapely.get_parts(shapely.Polygon(s(c), d).buffer(0).simplify(.03)) if q.geom_type == "Polygon" and q.area > .02]
    return o


class Vozicek:
    """Symbol vozíčku O 1 podle vzoru ze samotného snímku: shoda s otočeným vzorem, poloha a úhel; místo obrysu se pak kreslí čistý tvar."""

    def __init__(self):
        B = [cv2.cvtColor(Z5.orto5(x - .12 - 1.8, z - .02 - 1.8, 72), cv2.COLOR_BGR2GRAY).astype(np.float32) for x, z in VOZIK]
        B = sum(b / b.mean() for b in B) / 2
        self.V = [(u, cv2.warpAffine(B, cv2.getRotationMatrix2D((35.5, 35.5), u, 1.), (72, 72), borderMode=cv2.BORDER_REPLICATE)[23:49, 23:49]) for u in range(0, 360, 10)]

    def __call__(self, g, x, y):
        a, b = int(x) - 22, int(y) - 22
        v = g[max(b, 0):b + 45, max(a, 0):a + 45].astype(np.float32)
        if min(v.shape) < 30:
            return 0, 0, 0, 0
        r = max(((*(lambda q: (q[1], q[3]))(cv2.minMaxLoc(cv2.matchTemplate(v, s, cv2.TM_CCOEFF_NORMED))), u) for u, s in self.V), key=lambda q: q[0])
        return r[0], max(a, 0) + r[1][0] + 13, max(b, 0) + r[1][1] + 13, r[2]

    KOLO = .14                                           # střed kola od středu symbolu ve směru těla (m)

    @staticmethod
    def tvar(c, uhel):
        """Kolo, tělo s opěradlem, noha a hlava; velikost 1,1 m."""
        w = np.radians(uhel)
        e, n = np.array([np.cos(w), -np.sin(w)]), np.array([np.sin(w), np.cos(w)])
        q = lambda u, v: np.asarray(c) + e * (u + .27) + n * v
        car = lambda P, d: shapely.LineString(P).buffer(d / 2, cap_style="round", quad_segs=3)
        kolo = shapely.difference(shapely.Point(q(-.13, 0)).buffer(.29, quad_segs=6), shapely.Point(q(-.13, 0)).buffer(.17, quad_segs=6))
        return shapely.union_all([kolo, car([q(.10, .06), q(.42, -.06)], .13), car([q(.12, -.02), q(.06, .26), q(-.18, .44)], .10), shapely.Point(q(.55, -.10)).buffer(.085, quad_segs=3)]).simplify(.01)


def kolo(g, x, y):
    """O kolik je prstenec kola světlejší než jeho střed: skvrna bez díry není symbol."""
    w = np.arange(24) / 24 * 2 * np.pi
    v = lambda a, b, r: cv2.remap(g, (a + r * np.cos(w)).astype(np.float32)[None], (b + r * np.sin(w)).astype(np.float32)[None], cv2.INTER_LINEAR)[0].astype(float)
    return max(np.percentile(v(x + a, y + b, r), 20) - v(x + a, y + b, .6).mean() for a in range(-3, 4) for b in range(-3, 4) for r in (4., 4.6, 5.2))


def vyber():
    """Z surových kusů ty, kterým se dá věřit: u ulice nebo na parkovišti, výrazné, stejnoměrně bílé, viditelné na obou snímcích."""
    K = vystup("zbytky_surove.pkl")
    P = np.array([k[0] for k in K], object)
    v = np.array([k[2:6] for k in K], float)
    a = shapely.area(P)
    S = [t for t in vystup("plochy.pkl") if t[0] in ("vozovka", "parkoviste")]
    kod = np.array([t[1] for t in S])[STRtree(np.array([t[2] for t in S], object)).nearest(shapely.centroid(P))]
    U = STRtree([shapely.LineString([(q[0], -q[1]) for q in e[7]]) for e in json.load(open(SIT, encoding="utf-8"))["edges"]])
    d = U.query_nearest(shapely.centroid(P), return_distance=True, all_matches=False)[1]
    plny = a / np.maximum(shapely.area(shapely.convex_hull(P)), 1e-6)
    vozik = np.array([k[1] == "vozik" for k in K])
    ok = (a > .12) & (v[:, 1] > 42) & (v[:, 2] > .8) & (v[:, 0] < np.where(plny > .7, .42, .30)) & (kod != 796) & ((d < 9) | (kod == 704)) | vozik | shapely.within(P, HR)
    print("vybráno", int(ok.sum()), "z", len(K), "%.0f m2" % a[ok].sum(), "vozíčků", int(vozik.sum()))
    G = vystup("znaceni.pkl")
    uloz("zbytky.pkl", [("zluta" if k[6] else "bila", k[0]) for k, q in zip(K, ok) if q])
    uloz("znaceni.pkl", [z for z in G if len(z) < 3 or z[2] != "zbytek"] + [("zluta" if k[6] else "bila", k[0], "zbytek") for k, q in zip(K, ok) if q])


def dlazdice(x, z, T, tz, G, leto, voz):
    n = DIL + 2 * OKRAJ
    x0, z0 = x - OKRAJ / PX, z - OKRAJ / PX
    b = shapely.box(x0, z0, x0 + n / PX, z0 + n / PX)
    v = T.query(b, predicate="intersects")
    if not len(v):
        return []
    m = maska(T.geometries[v], x0, z0, n)
    if m.sum() < 2000:
        return []
    I5 = Z5.orto5(x0, z0, n)
    g = cv2.cvtColor(I5, cv2.COLOR_BGR2GRAY)
    med = cv2.medianBlur(g, 71).astype(np.float32)
    hriste = shapely.intersects(HR, b)
    l = leto(x0, z0, n)
    ml = cv2.medianBlur(l, 71).astype(np.float32)
    zn = cv2.dilate(maska(G[tz.query(b, predicate="intersects")], x0, z0, n), np.ones((7, 7), np.uint8))
    W = ((g - med > 26) & (m > 0) & (zn == 0)).astype(np.uint8)
    W = cv2.morphologyEx(W, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    L = cv2.dilate((l - ml > 17).astype(np.uint8), np.ones((5, 5), np.uint8))
    okraj = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    d = cv2.distanceTransform(W, cv2.DIST_L2, 5)
    zn2 = cv2.dilate(zn, np.ones((3, 3), np.uint8))
    k, I, st, c = cv2.connectedComponentsWithStats(W, connectivity=8)
    o = []
    for i in range(1, k):
        a, b_, w, h, s = st[i]
        if s < (14 if hriste else 22) or not (OKRAJ <= c[i][0] < OKRAJ + DIL and OKRAJ <= c[i][1] < OKRAJ + DIL) or max(w, h) > 260 or a < 4 or b_ < 4 or a + w > n - 4 or b_ + h > n - 4:
            continue
        q = I[b_:b_ + h, a:a + w] == i
        if not (.9 if hriste else 1.3) < d[b_:b_ + h, a:a + w][q].max() < 7.5:
            continue
        if .09 < s / PX ** 2 < .75 and 9 < max(w, h) < 32:
            r = voz(g, *c[i])
            if r[0] > .82 and kolo(g, r[1] + voz.KOLO * PX * np.cos(np.radians(r[3])), r[2] - voz.KOLO * PX * np.sin(np.radians(r[3]))) > (20 if r[0] < .84 else 9):
                o.append((voz.tvar((x0 + r[1] / PX, z0 + r[2] / PX), r[3]), "vozik", 0., 0., 1., 0., False))
                continue
        if L[b_:b_ + h, a:a + w][q].mean() < .62 or (okraj[b_:b_ + h, a:a + w][q] < 5).mean() > .45:
            continue
        if (zn2[b_:b_ + h, a:a + w][q] > 0).mean() > .30 or (g - med)[b_:b_ + h, a:a + w][q].mean() < 34:
            continue
        kon = (g - med)[b_:b_ + h, a:a + w][q]
        b_lab = cv2.cvtColor(I5[b_:b_ + h, a:a + w][q].mean(0).round().astype(np.uint8)[None, None], cv2.COLOR_BGR2LAB)[0, 0, 2] - 128.
        o += [(p, "kus", float(kon.std() / kon.mean()), float(kon.mean()), float(L[b_:b_ + h, a:a + w][q].mean()), float(d[b_:b_ + h, a:a + w][q].max() / PX), b_lab > 15) for p in obrys(g, med, (a, b_, w, h), x0, z0, 22.)]
    return o


def _sloupec(a):
    x, P, G = a
    cv2.setNumThreads(1)
    b = shapely.box(x - 4, -2000, x + DIL / PX + 4, 2000)
    P, G = P[shapely.intersects(P, b)], G[shapely.intersects(G, b)]
    T, tz, leto, voz = STRtree(P), STRtree(G), Leto(), Vozicek()
    return [p for z in np.arange(DOSAH[1] + 4, DOSAH[3] - DIL / PX - 4, DIL / PX) for p in dlazdice(x, z, T, tz, G, leto, voz)]


def main():
    S = vystup("plochy.pkl")
    P = np.array([s[2] for s in S if s[0] in ("vozovka", "parkoviste")], object)
    G = np.array([q[1] for q in vystup("znaceni.pkl") if len(q) < 3 or q[2] != "zbytek"], object)
    T, tz = STRtree(P), STRtree(G)
    A = np.load(OUT + "auta5.npy")
    c, s = np.cos(A[:, 2]), np.sin(A[:, 2])
    u, v = np.c_[c, s] * A[:, 3:4] / 2, np.c_[-s, c] * A[:, 4:5] / 2
    ta = STRtree(shapely.polygons(np.stack([A[:, :2] + u + v, A[:, :2] + u - v, A[:, :2] - u - v, A[:, :2] - u + v], 1)))
    k = DIL / PX
    if len(sys.argv) > 1:                                # jen okolí jednoho místa: x,z
        x, z = map(float, sys.argv[1].split(","))
        o = dlazdice(x - k / 2, z - k / 2, T, tz, G, Leto(), Vozicek())
    else:
        X = np.arange(DOSAH[0] + 4, DOSAH[2] - k - 4, k)
        with ProcessPoolExecutor(2) as e:
            o = [p for q in e.map(_sloupec, [(x, P, G) for x in X]) for p in q]
    V, o = o, np.array([q[0] for q in o], object)
    i, j = ta.query(o, predicate="intersects")            # co leží na autě z jara, mohlo by být i na autě z léta
    na = np.zeros(len(o))
    np.maximum.at(na, i, shapely.area(shapely.intersection(o[i], ta.geometries[j])) / np.maximum(shapely.area(o[i]), 1e-6))
    uloz("zbytky_surove.pkl", [q for q, v in zip(V, na) if v < .3])
    vyber()


if __name__ == "__main__":
    main()
