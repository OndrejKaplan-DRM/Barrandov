"""Povrch dětských hřišť a sportovišť podle snímku 5 cm → hriste_povrch.pkl [(materiál, Polygon)] a sporty.pkl [(Polygon, značky OSM, materiál)].

Mapa zná jen „hřiště“ bez povrchu, proto býval všude zelený koberec – i na louce, na oválu a na písku. Povrch se čte z barvy: písek je světlý a teplý,
tráva zelená, guma sytá, kačírek světlý a šedý, tartan a antuka červené. Stín a holé větve o povrchu nevypovídají, tam rozhoduje osvětlené okolí
a letní snímek: šedá zem pod holým stromem, která je v létě zelená, není asfalt.
Ohraničená sportoviště z OSM dostanou jeden povrch (značka surface, jinak barva středu) a obrys podle technické mapy, když tam totéž hřiště je.
"""
import math
import sys

import cv2
import numpy as np
import shapely
from shapely.geometry import Point, Polygon

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

import znaceni5 as Z5  # noqa: E402
from spolecne import X0, X1, Z0, Z1, uloz, vystup  # noqa: E402
from zelen_leto import orto10, vyhlad  # noqa: E402

KROK = .10                                  # m na bod při třídění
# střed barvy (a, b v Lab), tolerance a nejnižší jas
BARVY = {"pisek": (4., 16., 5., 58), "trava": (-5., 17., 6., 32), "guma_modra": (-3., -14., 4.6, 48), "tartan": (24., 15., 7., 36), "guma_okr": (9., 31., 7., 58), "mlat": (1.2, 8., 3.2, 64),
         "guma_zelena": (-13., 4., 5., 40), "antuka": (17., 28., 7., 48), "chodnik": (.5, 6., 3., 42), "bily": (1., 7., 6., 80), "umela": (-20., 14., 5., 28)}
DETSKE = ("pisek", "trava", "guma_modra", "tartan", "guma_okr", "mlat", "guma_zelena")
SPORT = ("trava", "tartan", "antuka", "chodnik", "bily", "guma_zelena")
SKOLKA = ("trava", "pisek", "guma_modra", "tartan", "guma_okr", "guma_zelena")     # zahrada školky: šedou nechává mapě, je to terasa nebo chodník
MATERIAL = {"bily": "pisek"}
NEJ = {"pisek": 4, "trava": 4, "mlat": 4, "chodnik": 14, "bily": 6}             # nejmenší skvrna m²; ostatní 9 (menší barevná skvrna je prvek, ne povrch)
# místa, kde stín, stromy nebo drobné prvky snímek zakrývají: povrch zapsaný ručně podle viditelné části (uvnitř plochy → povrch)
RUCNE = {(-241, -271): "pisek", (138, -275): "pisek", (300, -231): "pisek", (428, -314): "pisek", (-118, -219): "pisek", (-31, 20): "pisek", (-130, 80): "pisek", (1156, 104): "hlina",
         (-1640, 465): "chodnik", (504, 1177): "les", (732, 1155): "mlat", (-372, 549): "mlat", (-680, 450): "pisek", (-430, 156): "pisek", (-69, -350): "pisek", (-334, 196): "umela",
         (752, -1124): "les", (715, -1130): "les", (88, 74): "trava", (63, -545): "trava", (274, -496): "trava", (253, -490): "trava", (262, -490): "trava", (-91, -76): "guma_okr",
         (-512, 717): "trava", (931, -132): "pisek", (-624, 676): "umela"}
# okrová guma má na snímku stejnou barvu jako písek; terasy a kruhy školek, kde je to podle tvaru guma
OKR = ((-292, 404.5), (-286, 406), (-453, 284), (-59.5, -370), (-54.5, -377), (-438, 277), (-70, -397), (-66.5, -395.5), (-73, -394.5), (-298, 430), (-279, 416), (-402, 257), (-118.5, -54.5))
OVALY = ((188, -551), (-551, 726))           # atletické dráhy: střed hřiště uprostřed; tvar se dopočítá


def oblasti(druhy, klic="leisure"):
    N, W, _ = geo.osm()
    O = []
    for n, t in W.values():
        if len(n) > 3 and n[0] == n[-1] and t.get(klic) in druhy:
            q = [N[k][:2] for k in n if k in N]
            if len(q) > 3:
                p = Polygon([(x, -y) for x, y in q]).buffer(0)
                if p.geom_type == "Polygon" and X0 < p.centroid.x < X1 and Z0 < p.centroid.y < Z1:
                    O.append((p, t))
    return O


def rucne(p):
    return next((v for (x, z), v in RUCNE.items() if p.distance(Point(x, z)) < .5 and p.area < 4200), None)


def barva(p, n=500):
    """Střední barva osvětlené části plochy (jas, a, b); None mimo snímek."""
    b, rng, P = p.bounds, np.random.default_rng(1), []
    for _ in range(20):
        q = np.c_[rng.uniform(b[0], b[2], 3000), rng.uniform(b[1], b[3], 3000)]
        P += list(q[shapely.contains_xy(p, q[:, 0], q[:, 1])])
        if len(P) > n:
            break
    if not P:
        return None
    P = np.array(P[:n])
    P = P[np.lexsort((P[:, 1] // 204.8, P[:, 0] // 204.8))]
    C = np.array([Z5.orto5(x - .1, z - .1, 4).reshape(-1, 3).mean(0) for x, z in P])
    if C.mean() < 3:
        return None
    L = cv2.cvtColor(C.astype(np.uint8)[None], cv2.COLOR_BGR2LAB)[0].astype(float)
    k = L[:, 0] > np.percentile(L[:, 0], 40)
    return np.r_[np.median(L[k, 0]) / 2.55, np.median(L[k, 1]) - 128, np.median(L[k, 2]) - 128]


def sporty(H):
    """Ohraničená sportoviště: obrys z technické mapy (je přesnější), když tam totéž hřiště je, jinak z OSM; povrch podle značky nebo barvy."""
    t = shapely.STRtree(H)
    o = []
    for p, z in sorted(oblasti(("pitch",)), key=lambda q: q[0].area):
        for j in t.query(p, predicate="intersects"):
            if H[j].intersection(p).area > .82 * max(H[j].area, p.area):
                p = Polygon(H[j].exterior)
                break
        s, su, c = z.get("sport", ""), z.get("surface", ""), barva(p) if p.centroid.x < 1240 else None
        r = rucne(p)
        if r:
            m = r
        elif su == "artificial_turf":
            m = "umela"
        elif su == "sand" or "beach" in s:
            m = "pisek"
        elif su == "grass":
            m = "trava"
        elif c is None:
            m = "antuka" if s == "tennis" else "chodnik" if su in ("asphalt", "concrete") else "trava"
        elif c[1] > 9:
            m = "antuka" if c[2] > 21 else "tartan"
        elif c[1] < -3.4 and L_S(p)[0] < 75:
            m = "umela"                     # malé zelené hřiště s lajnami; velké zelené je trávník
        elif c[2] < 9.5 and c[0] > 46:
            m = "beton" if c[0] > 69 else "chodnik"
        else:
            m = "umela" if s == "tennis" else "trava"
        o.append((p, z, m))
    return o


def L_S(p):
    r = np.asarray(p.minimum_rotated_rectangle.exterior.coords)
    a, b = np.hypot(*(r[1] - r[0])), np.hypot(*(r[2] - r[1]))
    return max(a, b), min(a, b)


def tridit(p, tridy):
    """Povrch každého bodu v obdélníku kolem plochy: index do tridy, levý horní roh a snímek."""
    b = p.bounds
    x0, z0 = np.floor(b[0]) - 1, np.floor(b[1]) - 1
    n = int(np.ceil(max(b[2] - x0, b[3] - z0) + 1)) * 20
    a = Z5.orto5(x0, z0, n)
    if a.mean() < 3:
        return None
    k = int(round(KROK / .05))
    a = cv2.resize(a, (n // k, n // k), interpolation=cv2.INTER_AREA)
    L = cv2.cvtColor(cv2.medianBlur(a, 5), cv2.COLOR_BGR2LAB).astype(np.float32)
    l, u, v = L[..., 0] / 2.55, L[..., 1] - 128, L[..., 2] - 128
    s = cv2.GaussianBlur(l, (0, 0), 3)
    hrube = np.sqrt(np.maximum(cv2.GaussianBlur(l * l, (0, 0), 3) - s * s, 0))
    W = []
    for t in tridy:
        ca, cb, tol, jas = BARVY[t]
        w = np.exp(-.5 * ((u - ca) ** 2 + (v - cb) ** 2) / tol ** 2)
        w[(l < jas) | (hrube > (7.5 if t in ("pisek", "mlat", "trava", "chodnik") else 14))] = 0
        if t in ("chodnik", "pisek"):
            w[l > 78] *= .3
        W.append(w)
    q = orto10(x0, z0, l.shape[0], "l").astype(np.float32)
    s = q.sum(2) + 1
    leto = ((2 * q[..., 1] - q[..., 0] - q[..., 2]) / s > .055) & ((q[..., 0] - q[..., 2]) / s < .06)
    if "chodnik" in tridy:
        W[tridy.index("chodnik")][leto] = 0
    if "guma_zelena" in tridy:                                      # umělý trávník je zelený celý rok: čáry a stíny na něm nejsou tráva
        leto &= cv2.GaussianBlur(W[tridy.index("guma_zelena")].astype(np.float32), (0, 0), 25) < .12
    W[tridy.index("trava")][leto & (np.max(W, 0) < .12)] = .3
    plat = np.max(W, 0) > .12
    V = np.zeros((*l.shape, len(tridy)), np.float32)
    for si, k in ((.35, 1.), (1.2, .12), (4., .012)):           # hranice určuje blízké okolí, díry ve stínu a pod stromy vzdálenější
        for i, w in enumerate(W):
            if si > 2 and tridy[i] in ("guma_modra", "guma_okr", "guma_zelena", "tartan", "antuka", "umela", "bily"):
                continue                                         # guma a koberec mají hranu, pod stromy se nerozlévají
            V[..., i] += k * cv2.GaussianBlur(np.where(plat, w, 0).astype(np.float32), (0, 0), si / KROK)
    m = V.argmax(-1)
    m[V.max(-1) < 1e-5] = tridy.index("trava")
    return m, np.array([x0, z0]), a


def plochy(m, roh, p, i, nej):
    """Obrysy jedné třídy uvnitř plochy, vyhlazené (malé skvrny se vynechají)."""
    q = (m == i).astype(np.uint8)
    q = cv2.morphologyEx(cv2.morphologyEx(q, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    K, H = cv2.findContours(q, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    o = []
    for k, c in enumerate(K):
        if len(c) < 8 or H[0][k][3] >= 0:
            continue
        d = [K[j][:, 0] for j in range(len(K)) if H[0][j][3] == k and len(K[j]) > 40]
        o.append(Polygon(c[:, 0] * KROK + roh + KROK / 2, [e * KROK + roh + KROK / 2 for e in d]).buffer(0))
    if not o:
        return []
    g = vyhlad(shapely.union_all(o).buffer(.5).buffer(-1.).buffer(.5), .8).simplify(.06)
    g = shapely.intersection(g, p, grid_size=.005)
    return [x for x in shapely.get_parts(g) if x.geom_type == "Polygon" and x.area > nej]


def oval(c):
    """Atletická dráha: střed, směr, polovina rovinky, vnitřní a vnější poloměr – nejlepší shoda s červenou plochou na snímku."""
    from scipy.optimize import minimize
    okoli = Point(c).buffer(95)
    m, roh, _ = tridit(okoli, SPORT)
    k = 5
    t = cv2.resize((m == SPORT.index("tartan")).astype(np.float32), (m.shape[1] // k, m.shape[0] // k), interpolation=cv2.INTER_AREA)
    y, x = np.mgrid[:t.shape[0], :t.shape[1]]
    X, Y = x * KROK * k + roh[0] + .25, y * KROK * k + roh[1] + .25
    sit = lambda q, r: 1 / (1 + np.exp(np.clip((q - r) / .35, -30, 30)))

    def vzdal(v):
        ca, sa = math.cos(v[2]), math.sin(v[2])
        a, b = (X - v[0]) * ca + (Y - v[1]) * sa, -(X - v[0]) * sa + (Y - v[1]) * ca
        return np.hypot(np.maximum(np.abs(a) - v[3], 0), b)

    def cena(v):
        if not (10 < v[3] < 60 and 12 < v[4] < 40 and 2 < v[5] < 14):
            return 1e9
        d = vzdal(v)
        r = sit(d, v[4] + v[5]) - sit(d, v[4])
        return -(r * t).sum() + .75 * (r * (1 - t)).sum()

    nej = None
    for u in np.radians(np.arange(0, 180, 15)):
        for h in (22, 34, 44):
            for r in (18, 24, 31):
                q = np.array([c[0], c[1], u, h, r, 5.])
                e = cena(q)
                if nej is None or e < nej[0]:
                    nej = (e, q)
    q = nej[1]
    for _ in range(3):
        q = minimize(cena, q, method="Nelder-Mead", options=dict(maxiter=900, xatol=.01, fatol=.5, initial_simplex=q + np.r_[np.zeros((1, 6)), np.diag([4, 4, .12, 4, 3, 1.5])])).x
    return q, -cena(q) / t.sum()


def ovalu(v, r):
    """Obrys dráhy ve vzdálenosti r od středové úsečky."""
    d = np.array([math.cos(v[2]), math.sin(v[2])]) * v[3]
    return shapely.LineString([np.array(v[:2]) - d, np.array(v[:2]) + d]).buffer(r, quad_segs=24)


def main():
    nahled = "-n" in sys.argv
    S = vystup("plochy.pkl")
    H = [s[2] for s in S if s[0] == "hriste"]
    out, sez, hotovo, drahy = [], [], [], []
    volne = lambda p: shapely.difference(p, shapely.union_all(hotovo), grid_size=.005) if hotovo else p

    def dej(k, p):
        for q in shapely.get_parts(volne(p)):
            if q.geom_type == "Polygon" and q.area > .3:
                out.append((MATERIAL.get(k, k), q))
        hotovo.append(p)

    for c in OVALY:
        v, shoda = oval(c)
        n = max(3, round(v[5] / 1.22))
        r = shapely.difference(ovalu(v, v[4] + v[5]), ovalu(v, v[4]))
        drahy.append((v, n))
        sez.append(("ovál", *[round(float(q), 2) for q in v], "drah", n, "shoda", round(float(shoda), 2)))
        out.append(("tartan", r))
        hotovo.append(r)
    sp = sporty(H)
    for p, t, m in sp:
        dej(m, p)
    skolky = [p for p, _ in oblasti(("kindergarten",), "amenity") if p.centroid.x < 1240]
    prac = [(p, DETSKE) for p, t in oblasti(("playground", "fitness_station"))] + [(p, SPORT) for p in H] + [(p, SKOLKA) for p in skolky]
    for p, tridy in prac:
        c = p.representative_point()
        zb = volne(p)
        if zb.area < .5:
            continue
        r = rucne(p) or (None if c.x < 1240 else "trava")
        T = None if r else tridit(p, tridy)
        if T is None:
            dej(r or "trava", p)
            continue
        m, roh, a = T
        podil = {}
        nove = []
        for i, k in enumerate(tridy):
            for q in plochy(m, roh, p, i, NEJ.get(k, 9)):
                k = "umela" if tridy is SPORT and k == "guma_zelena" else k       # zelený lem u velkého hřiště je umělý trávník, ne guma
                nove.append((k, q))
                podil[k] = podil.get(k, 0) + q.area
        for k, q in sorted(nove, key=lambda q: q[1].area):      # malé skvrny leží ve velkých
            dej(k, q)
        dej("trava", p)
        sez.append((round(c.x), round(c.y), {k: round(v) for k, v in podil.items()}))
        if nahled:
            BAR = dict(pisek=(60, 220, 255), trava=(60, 170, 60), guma_modra=(220, 120, 40), tartan=(40, 40, 220), guma_okr=(0, 130, 255), mlat=(255, 255, 255), guma_zelena=(160, 220, 60), antuka=(60, 110, 230), umela=(60, 220, 60),
                       chodnik=(150, 150, 150), bily=(255, 60, 255))
            f = min(3., 1500 / a.shape[0])
            y = cv2.resize(a, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC)
            for k, q in nove:
                for g in [q.exterior, *q.interiors]:
                    cv2.polylines(y, [np.round((np.asarray(g.coords) - roh) / KROK * f).astype(np.int32)], True, BAR[k], 3, 16)
            cv2.imwrite("/tmp/hr/%d_%d.jpg" % (round(c.x), round(c.y)), y)
    okr = [Point(q) for q in OKR]
    out = [("guma_okr" if k == "pisek" and any(q.distance(b) < .3 for b in okr) else k, q) for k, q in out]
    for s in sez:
        print(*s)
    uloz("hriste_povrch.pkl", out)
    uloz("sporty.pkl", dict(sporty=sp, drahy=drahy))
    c = {}
    for k, q in out:
        c[k] = c.get(k, 0) + q.area
    print("ploch", len(out), "sportovišť", len(sp), {k: round(v) for k, v in sorted(c.items(), key=lambda q: -q[1])})


if __name__ == "__main__":
    main()
