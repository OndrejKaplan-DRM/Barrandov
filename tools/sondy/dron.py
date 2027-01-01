"""Sonda 4 · dron: jestli domy, střechy, balkony a schodiště odpovídají skutečnosti a stavební logice.

python3 dron.py [jen kontrola, …]"""
import ctypes
import os
import subprocess
import sys
import tempfile
from collections import defaultdict

import cv2
import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely import STRtree
from shapely.geometry import Polygon

from zaklad import DATA, HRANICE, WEB, X0, X1, Z0, Z1, ZDE, Svet, Zprava, vystup

from opora import Opora  # noqa: E402
from spolecne import BUNKA  # noqa: E402

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

S = Svet()
Z = Zprava("dron")
POD_ZEMI = ("roof", "carport", "no", "garages")          # přístřešky a podzemní garáže nejsou domy


def chybi():
    """Domy z mapy (OSM, prosinec 2026) nad 38 m², pod kterými není v modelu střecha ani stavba."""
    from zastavba import NE, blizko                     # až tady: import čte výsledky světa
    N, W, _ = geo.osm()
    G = np.array([q[0] for q in vystup("budovy.pkl")["strechy"]] + [p for k, _, p in S.plochy if k in ("dum", "stavba")], object)
    G = shapely.make_valid(G)
    t = STRtree(G)
    n = plocha = 0
    for i, (u, tg) in W.items():
        if not tg.get("building") or tg["building"] in POD_ZEMI or u[0] != u[-1] or len(u) < 4:
            continue
        p = geo.pts(N, W[i])
        g = Polygon(np.c_[p[:, 0], -p[:, 1]]).buffer(0)
        if g.is_empty or g.area < 38:
            continue
        c = g.centroid
        if not (X0 + 4 < c.x < HRANICE and Z0 + 4 < c.y < Z1 - 4):
            continue
        if blizko(NE, c):                                # podzemní garáže a zbourané domy, které mapa ještě vede
            continue
        n += 1
        j = t.query(g, predicate="intersects")
        if len(j) and shapely.union_all(shapely.intersection(G[j], g)).area > .3 * g.area:
            continue
        plocha += g.area
        Z.nalez("dům z mapy v modelu chybí", c.x, c.y, g.area, "%s %s, %.0f m2" % (tg["building"], tg.get("name", ""), g.area))
    Z.mira("domů z mapy v oblasti", n)
    Z.mira("chybějící zastavěná plocha", plocha, " m2", "0")


def navic():
    """Rovná hmota, kterou vidí jarní výškový model i letní fotogrammetrie, a v našem modelu na jejím místě nic nestojí."""
    import pickle

    import domy_mimo
    import koruny_leto
    import kulisy_film
    from budovy0 import nacti_vse, pudorys
    from hmoty import povrch
    from spolecne import O, OUT
    H, T = povrch()
    S_, C = koruny_leto.fotogrammetrie(*H.shape)
    stoji = {w[1] for w in vystup("steny.pkl")["steny"]}
    P = [pudorys(np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1)) for k, q in nacti_vse()[0].items() if k in stoji]
    with open(OUT + "uzly/reseni.pkl", "rb") as f:
        U = pickle.load(f)
    P += [s[0] for s in vystup("budovy.pkl")["strechy"]] + [r["mostovka"] for r in U["mosty"]] + [d["g"] for d in U.get("dvory", ())] + list(shapely.get_parts(kulisy_film.pudorysy()))
    m = np.zeros(H.shape, np.uint8)
    for p in P:
        for g in shapely.get_parts(shapely.make_valid(p)):
            if g.geom_type == "Polygon" and g.area > .5:
                cv2.fillPoly(m, [np.round((np.asarray(r.coords)[:, :2] - (X0, Z0)) * 32 - 8).astype(np.int32) for r in (g.exterior, *g.interiors)], 1, 8, 4)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8)) > 0
    zle = domy_mimo.najdi(H, T, m | (np.abs(H - S_) > .8), koruny_leto.zelene(C), 24.)
    zle = [q for q in zle if q[3] > 2.3]
    for a, x, z, v in zle:
        Z.nalez("stavba, kterou model nemá", x, z, a, "%.0f m2, výška %.1f m" % (a, v))
    Z.mira("chybějící stavby proti měření", sum(q[0] for q in zle if q[1] < HRANICE), " m2", "0")


def mosty():
    """Každá cesta, která v mapě vede po mostě a má pod sebou prohlubeň, musí mít v modelu mostovku."""
    from zdroje import Zdroje, uroven
    U = Zdroje()
    D = shapely.union_all([m["obrys"] for m in U.mosty.values()]).buffer(1.)
    n = 0
    for l, t in zip(U.osm["cesty"], U.osm["c_vl"]):
        if t.get("bridge") in (None, "no") or uroven(t) < 0 or t.get("highway") in ("proposed", "construction") or l.length < 4:
            continue
        c = shapely.get_coordinates(l)
        if c[:, 0].min() < X0 + 6 or c[:, 0].max() > X1 - 6 or c[:, 1].min() < Z0 + 6 or c[:, 1].max() > Z1 - 6:
            continue
        n += 1
        e = (c[-1] - c[0]) / max(np.hypot(*(c[-1] - c[0])), 1e-9)
        q = c[0] + e * np.linspace(-1.5, np.hypot(*(c[-1] - c[0])) + 1.5, 40)[:, None]
        y = U.vyska(*q.T)
        volno = float((np.linspace(y[0], y[-1], 40) - y).max())
        if volno > (.6 if t.get("highway") in ("footway", "path", "cycleway", "steps", "pedestrian") else 1.2) and shapely.intersection(l, D).length < .5 * l.length:
            Z.nalez("most z mapy v modelu chybí", l.centroid.x, l.centroid.y, volno, "%s %.0f m, volno %.1f m" % (t.get("highway") or t.get("railway"), l.length, volno), c[-1] - c[0])
    Z.mira("mostů v mapě", n)


def _povrch():
    """Výškový model povrchu − 300 m v mřížce po půl metru."""
    P = np.load(DATA + "vysky_dmp_05m.npy", mmap_mode="r")
    i0, j0 = int((X0 + 2304) * 2), int((Z0 + 1792) * 2)
    return np.asarray(P[j0:j0 + int(Z1 - Z0) * 2, i0:i0 + int(X1 - X0) * 2], np.float32) - 300


def _vyrez(g, okraj=0.):
    """Maska mnohoúhelníku a výřez mřížky: (řez, maska)."""
    x0, z0, x1, z1 = g.bounds
    a, b = max(int((x0 - X0) * 2) - 2, 0), max(int((z0 - Z0) * 2) - 2, 0)
    c, d = min(int((x1 - X0) * 2) + 3, int(X1 - X0) * 2), min(int((z1 - Z0) * 2) + 3, int(Z1 - Z0) * 2)
    m = np.zeros((max(d - b, 1), max(c - a, 1)), np.uint8)
    for q in shapely.get_parts(g.buffer(okraj)):
        if q.geom_type == "Polygon" and not q.is_empty:
            cv2.fillPoly(m, [np.round((np.asarray(r.coords)[:, :2] - (X0, Z0)) * 32 - 8 - np.array([a, b]) * 16).astype(np.int32) for r in (q.exterior, *q.interiors)], 1, 8, 4)
    return np.s_[b:b + m.shape[0], a:a + m.shape[1]], m > 0


def _strechy():
    """Ploché střechy modelu, které jsou vidět shora: [(mnohoúhelník, výška, dům)]; plochy schované pod vyšší střechou ne."""
    L = [(p, y, b) for p, y, b, _ in vystup("budovy.pkl")["strechy"] if p.area > 4 and X0 + 3 < p.centroid.x < HRANICE]
    P, Y = np.array([q[0] for q in L], object), np.array([q[1] for q in L])
    c = shapely.get_coordinates(shapely.point_on_surface(P))
    k = Y > S.vyska(c[:, 0], c[:, 1]) + 1.8              # spodky těles pod zemí nejsou střechy
    L, P, Y = [q for q, m in zip(L, k) if m], P[k], Y[k]
    a, b = STRtree(P).query(P, predicate="intersects")
    k = Y[b] > Y[a] + .5
    a, b = a[k], b[k]
    pod = np.bincount(a, shapely.area(shapely.intersection(shapely.make_valid(P[a]), shapely.make_valid(P[b]))), len(P)) / shapely.area(P)
    return [q for q, m in zip(L, pod) if m < .5]


def strechy():
    """Výška plochých střech proti modelu povrchu; nový dům od měření přibýt mohl, starý musí sedět."""
    H = _povrch()
    n = zle = 0
    od = []
    for p, y, b in _strechy():
        q = p.buffer(-1.)
        if q.is_empty or q.area < 20 or b >= 900000:
            continue
        r, m = _vyrez(q)
        v = H[r][m]
        if len(v) < 40:
            continue
        n += 1
        d = float(np.median(v)) - y
        od.append(abs(d))
        if abs(d) > 1.:
            zle += 1
            Z.nalez("střecha v jiné výšce", q.centroid.x, q.centroid.y, d, "model povrchu %+.1f m, plocha %.0f m2" % (d, p.area))
    Z.mira("střecha proti měření, medián", np.median(od), " m", "< 0,3")
    Z.mira("střech o víc než 1 m jinde", 100 * zle / n, " %")


def _model():
    """Výška modelu domů při pohledu shora (síť, kterou kreslí aplikace) ve stejné mřížce jako model povrchu; mimo domy −999."""
    so = os.path.join(tempfile.gettempdir(), "vyska3d.so")
    subprocess.check_call(["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-o", so, os.path.join(ZDE, "vyska3d.c"), "-lm"])
    L = ctypes.CDLL(so)
    F = np.ctypeslib.ndpointer(np.float32, flags="C")
    L.vyska3d.argtypes = [F, ctypes.c_int, F, ctypes.c_int, ctypes.c_int, ctypes.c_float, ctypes.c_float, ctypes.c_float]
    J, D = S.json("domy"), np.memmap(WEB + "domy.bin", np.uint8, "r")
    H = np.full((int(Z1 - Z0) * 2, int(X1 - X0) * 2), -999, np.float32)
    for i, j, od, nv, ni, wide, *_ in J["bunky"]:
        q = np.frombuffer(D[od:od + nv * 8].tobytes(), np.uint16).reshape(-1, 4)
        v = np.c_[q[:, 0] / 200. - 100 + i * BUNKA, q[:, 1] / 200. - 163.84, q[:, 2] / 200. - 100 + j * BUNKA].astype(np.float32)
        o = od + nv * (8 + 4 + 4)
        I = np.frombuffer(D[o:o + ni * (4 if wide else 2)].tobytes(), np.uint32 if wide else np.uint16)
        t = np.ascontiguousarray(v[I].reshape(-1, 9))
        L.vyska3d(t, len(t), H, H.shape[1], H.shape[0], X0, Z0, .5)
    return H


def tvar():
    """Tvar domů proti měření: co z modelu shora vyčnívá, nebo naopak chybí (věžička, strojovna, komín, přístavba)."""
    H, M = _povrch(), _model()
    dum = np.zeros(H.shape, np.uint8)
    P = [p for k, _, p in vystup("plochy0.pkl") if k == "dum" and p.area > 20]
    for p in P:
        r, m = _vyrez(p)
        dum[r] |= m.astype(np.uint8)
    for d in vystup("nove_domy.pkl"):                    # postavené až po měření povrchu
        r, m = _vyrez(d["p"], 2.)
        dum[r][m] = 0
    vnitr = cv2.erode(dum, np.ones((5, 5), np.uint8))    # 1 m od obrysu: hrany modelu povrchu jsou rozmazané
    R = np.where((vnitr > 0) & (M > -900), H - M, 0)
    c = (np.arange(R.shape[1]) < (HRANICE - X0) * 2)[None]
    ok = (vnitr > 0) & (M > -900) & c
    Z.mira("výška domů proti měření do 0,5 m", 100 * (np.abs(R[ok]) < .5).mean(), " % plochy", "co nejvíc")
    Z.mira("výška domů proti měření do 1 m", 100 * (np.abs(R[ok]) < 1).mean(), " % plochy")
    # tenké pruhy podél hran jsou posun o bod, ne chybějící část
    lo, hi = cv2.erode(M, np.ones((5, 5), np.uint8)), cv2.dilate(M, np.ones((5, 5), np.uint8))
    for jm, m in (("na domě něco chybí", (H - hi > .8) & ok), ("na domě něco přebývá", (lo - H > .8) & ok)):
        k, C, st, ce = cv2.connectedComponentsWithStats(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)))
        for a in range(1, k):
            if st[a, 4] < 12:                            # pod 3 m² to jsou drobnosti, ty se posuzují ze snímku
                continue
            x, y, w, h = st[a, :4]
            d = float(np.median(R[y:y + h, x:x + w][C[y:y + h, x:x + w] == a]))
            Z.nalez(jm, X0 + (ce[a][0] + .5) / 2, Z0 + (ce[a][1] + .5) / 2, st[a, 4] / 4 * d, "%.0f m2, %+.1f m" % (st[a, 4] / 4, d))


def _steny():
    D = defaultdict(list)
    for w in vystup("budovy.pkl")["info"]:
        D[w["b"]].append(w)
    return D


def balkony():
    """Lodžie a balkony jsou ve sloupcích: sloupec s dírou uprostřed je chyba čtení fasády."""
    n = der = 0
    for b, W in _steny().items():
        for w in W:
            if w["nk"] < 4:
                continue
            for o in w["okna"]:
                if o[4] != 1 or not o[-1]:
                    continue
                m = int(o[-1])
                k = [i for i in range(w["nk"]) if m >> i & 1]
                n += 1
                if len(k) < 2 or k[-1] - k[0] + 1 == len(k):
                    continue
                der += 1
                u = w["u0"] + (o[0] + o[1]) / 2
                Z.nalez("díra ve sloupci lodžií", w["ex"][0] * u + w["n"][0] * w["d"], w["ex"][1] * u + w["n"][1] * w["d"], k[-1] - k[0] + 1 - len(k), "podlaží %s z %d" % (k, w["nk"]), w["n"])
    Z.mira("sloupců lodžií", n)
    Z.mira("sloupců lodžií s dírou", 100 * der / max(n, 1), " %", "0")
    C = vystup("steny.pkl")
    L = np.asarray(C["lodz"], float)
    v = L[~Opora(C["steny"]).drzi(L)]                    # nad ustoupeným patrem nebo za rohem visel balkon ve vzduchu
    for l in v:
        Z.nalez("balkon bez zdi", l[0], l[2], l[4], "podlaha %.1f m" % l[1], (np.sin(l[3]), np.cos(l[3])))
    Z.mira("balkonů bez zdi", len(v), "", "0")


def patra():
    """Výška podlaží je na jednom domě stejná a okna sousedních stěn jsou v jedné řadě (schodišťová okna po podestách se nepočítají)."""
    n = a = c = 0
    for b, W in _steny().items():
        W = [(w, [o for o in w["okna"] if o[-1] and o[1] - o[0] > 1.1 and o[4] != 1]) for w in W if w["nk"] >= 4 and w["sir"] > 5]
        W = [(w, O) for w, O in W if O]
        if len(W) < 2:
            continue
        n += 1
        xz = lambda w: (w["ex"][0] * (w["u0"] + w["sir"] / 2) + w["n"][0] * w["d"], w["ex"][1] * (w["u0"] + w["sir"] / 2) + w["n"][1] * w["d"])
        P = np.array([w["P"] for w, _ in W])
        p = float(np.median(P))
        if np.ptp(P) > .12:
            a += 1
            w = W[int(np.argmax(np.abs(P - p)))][0]
            Z.nalez("různá výška podlaží na domě", *xz(w), np.ptp(P), "od %.2f do %.2f m" % (P.min(), P.max()), w["n"])
            continue
        # výška středu oken v rámci podlaží jako úhel; nejširší řada určuje dům
        f = [(w, [((w["y1"] - w["yp"] + o[2] - o[7] + o[3] / 2) % p) / p * 2 * np.pi for o in O]) for w, O in W]
        z = np.concatenate([[np.exp(1j * q) * w["sir"] / len(F) for q in F] for w, F in f])
        st = float(np.angle(z.sum()))
        d = [abs(float(np.angle(np.mean([np.exp(1j * (q - st)) for q in F])))) / 2 / np.pi * p for _, F in f]
        if max(d) > .45:
            c += 1
            w = f[int(np.argmax(d))][0]
            Z.nalez("řady oken sousedních stěn nenavazují", *xz(w), max(d), "o %.2f m" % max(d), w["n"])
    Z.mira("domů s různou výškou podlaží", 100 * a / n, " %", "0")
    Z.mira("domů s nenavazujícími řadami oken", 100 * c / n, " %", "ústupky a svah ano")


def okna():
    """Okna se nepřekrývají, nepřesahují stěnu a mají v domě jen pár rozměrů."""
    n = pr = mi = 0
    for b, W in _steny().items():
        for w in W:
            O = [o for o in w["okna"] if o[-1]]
            n += len(O)
            xz = lambda o: (w["ex"][0] * (w["u0"] + (o[0] + o[1]) / 2) + w["n"][0] * w["d"], w["ex"][1] * (w["u0"] + (o[0] + o[1]) / 2) + w["n"][1] * w["d"])
            for o in O:
                if o[0] < -.02 or o[1] > w["sir"] + .02:
                    mi += 1
                    Z.nalez("okno přes roh stěny", *xz(o), max(-o[0], o[1] - w["sir"]), "šířka stěny %.1f m" % w["sir"], w["n"])
            O.sort(key=lambda o: o[0])
            for i, o in enumerate(O):
                for q in O[i + 1:]:
                    if q[0] > o[1] - .04:
                        break
                    if int(o[-1]) & int(q[-1]) and o[4] != 1 and q[4] != 1 and min(o[2] - o[7] + o[3], q[2] - q[7] + q[3]) - max(o[2] - o[7], q[2] - q[7]) > .05:
                        pr += 1
                        Z.nalez("okna přes sebe", *xz(q), o[1] - q[0], "o %.2f m" % (o[1] - q[0]), w["n"])
    Z.mira("oken", n)
    Z.mira("oken přes sebe na 1000", 1000 * pr / n, "", "0")
    Z.mira("oken přes roh na 1000", 1000 * mi / n, "", "0")


def dominanty():
    """Komíny, věže, stožáry a tobogány z mapy: má je model? Vidí se přes půl čtvrti a 3D model města je nezná."""
    import dominanty as D
    N, W, _ = geo.osm()
    V = [(geo.pts(N, W[i])[:, :2].mean(0) * (1, -1), t) for i, (u, t) in W.items()] + [(np.array([q[0], -q[1]]), q[2]) for q in N.values() if len(q) > 2 and q[2]]
    M = [q[:2] for q in D.CTVERICE + D.STOZARY + D.SLOUPY] + [(-1015.3, 344.), (656, 78), (541, -50), (774, -176), (594.8, -443.2)]
    n, H = 0, None
    for c, t in V:
        if t.get("man_made") not in ("chimney", "tower", "mast", "silo") and t.get("attraction") != "water_slide" or not (X0 < c[0] < HRANICE and Z0 < c[1] < Z1):
            continue
        n += 1
        if min(np.hypot(*(np.array(m) - c)) for m in M) < 9:
            continue
        H = _model() if H is None else H                 # věž nebo silo může být i část domu
        i, j = int((c[0] - X0) * 2), int((c[1] - Z0) * 2)
        if H[j - 8:j + 9, i - 8:i + 9].max() < S.vyska(*c) + .75 * float(str(t.get("height", 8)).split()[0]):
            Z.nalez("komín, věž nebo stožár z mapy chybí", *c, 0, "%s %s m" % (t.get("man_made", t.get("attraction")), t.get("height", "?")))
    Z.mira("komínů, věží a stožárů v mapě", n)


def fasady():
    """Stěny domů sídliště, na kterých je na snímku hodně hran, ale v modelu skoro žádná okna: špatně přečtená fasáda."""
    import pickle

    import fasady4
    R, D = vystup("fasady3.pkl"), defaultdict(list)
    for w in vystup("budovy.pkl")["info"]:
        if w["A"] and w["sir"] * (w["y1"] - w["g"]) > 110:
            D[w["b"]].append(w)
    cele = zle = 0.
    for b, L in D.items():
        f = os.path.join(DATA, "fas", "%d.pkl" % b)
        if not os.path.exists(f):
            continue
        with open(f, "rb") as q:
            S_ = pickle.load(q)["walls"]
        for w in L:
            pl = w["sir"] * (w["y1"] - w["g"])
            cele += pl
            q = R.get((b, w["w"]))
            if w["w"] < len(S_) and (fasady4.podil(q) if q else 0.) < .08 and not (q and q.get("rucni")) and fasady4.struktura(S_[w["w"]]) > .2:
                zle += pl
                c = np.array(w["ex"]) * (w["u0"] + w["sir"] / 2) + np.array(w["n"]) * w["d"]
                Z.nalez("fasáda bez oken, která na snímku okna má", *c, pl, "%.0f m2, dům %d" % (pl, b), w["n"])
    Z.mira("fasád bez oken proti snímku", 100 * zle / max(cele, 1), " % plochy")


def odstiny():
    """Barva osluněných stěn proti fotogrammetrii: porovnává se jen odstín, jas závisí na expozici snímku."""
    R, V = vystup("fasady3.pkl"), vystup("barvy.pkl")
    I = {(w["b"], w["w"]): w for w in vystup("budovy.pkl")["info"] if w["A"]}
    cele = zle = 0.
    for b, (J, pal) in V.items():
        for i, x in J.items():
            r = R.get((b, i))
            if r is None or r.get("barvy") is not None or r["slunce"] < .6 or r["pole"].shape[:2] != x.shape:
                continue
            m = np.isfinite(r["pole"][..., 0]) & (r["vaha"] > 6)
            if m.sum() < 30:
                continue
            a, c, v, pl = np.log(np.clip(r["pole"][m], .012, 1)), np.log(np.clip(pal[x][m], .012, 1)), r["vaha"][m], r["sir"] * r["vys"]
            d = float(np.average(np.abs((c - c.mean(1, keepdims=True)) - (a - a.mean(1, keepdims=True))).max(1), weights=v))
            cele += pl
            if d > .3:
                zle += pl
                w = I.get((b, i))
                if w and pl > 120:
                    o = lambda q: "/".join("%.2f" % t for t in np.exp(np.average(q, 0, v)))
                    Z.nalez("jiná barva domu než na snímku", *(np.array(w["ex"]) * (w["u0"] + w["sir"] / 2) + np.array(w["n"]) * w["d"]), d, "dům %d, snímek %s, model %s" % (b, o(a), o(c)), w["n"])
    Z.mira("osluněných fasád v jiném odstínu", 100 * zle / max(cele, 1), " % plochy")


def schodiste():
    """Panelák nad čtyři podlaží: nad vchodem je schodiště s okny po podestách a na střeše strojovna výtahu nebo výlez."""
    D = _steny()
    L = _strechy()
    P = np.array([q[0] for q in L], object)
    Y = np.array([q[1] for q in L])
    A = shapely.area(P)
    t = STRtree(P)
    tv = cKDTree(np.array(S.json("strechy_veci")["vylez"], float).reshape(-1, 4)[:, [0, 2]])
    n = okno = stroj = 0
    for v in S.vchody["v"]:
        x, z, b = v[0], v[1], v[8]
        W = [w for w in D.get(b, []) if w["nk"] >= 5]
        if not W or not v[5] or x > HRANICE:
            continue
        q = []
        for w in W:
            u = (x - w["n"][0] * w["d"]) * w["ex"][0] + (z - w["n"][1] * w["d"]) * w["ex"][1] - w["u0"]
            e = abs(x * w["n"][0] + z * w["n"][1] - w["d"])
            if e < 3.5 and -1 < u < w["sir"] + 1:
                q.append((e, u, w))
        if not q:
            continue
        n += 1
        e, u, w = min(q, key=lambda a: a[0])
        nad = [o for o in w["okna"] if o[-1] and o[0] - 1.2 < u < o[1] + 1.2 and int(o[-1]).bit_count() >= w["nk"] - 3]
        okno += bool(nad)
        if not nad:
            Z.nalez("nad vchodem slepá stěna", x, z, w["nk"], "%s, %d podlaží" % (v[5], w["nk"]), w["n"])
        c = shapely.Point(x - w["n"][0] * 5, z - w["n"][1] * 5)
        j = t.query(c.buffer(6.5), predicate="intersects")
        hl = Y[j][A[j] > 90]
        if (len(hl) and ((A[j] < 90) & (Y[j] > hl.max() + 1.2)).any()) or tv.query([c.x, c.y])[0] < 7:
            stroj += 1
        elif w["nk"] >= 6:
            Z.nalez("nad schodištěm není strojovna ani výlez", c.x, c.y, w["nk"], "%s, %d podlaží" % (v[5], w["nk"]), w["n"])
    Z.mira("vchodů do domů s 5 a více podlažími", n)
    Z.mira("s okny nad vchodem", 100 * okno / max(n, 1), " %", "většina")
    Z.mira("se strojovnou nebo výlezem na střeše", 100 * stroj / max(n, 1), " %", "většina")


def pudorys():
    """Zvlněná stěna: zuby a lomy do 5° na obrysu, kde má být rovná čára. Počítá se, co je vidět: zub od 5 cm, průhyb stěny
    od 10 cm; oblouk (lomy stejným směrem za sebou) je skutečný tvar, ne vlna."""
    n = z_ = 0
    for p, y, b in _strechy():
        if p.area < 60:
            continue
        q = np.asarray(p.exterior.coords)[:-1]
        n += p.length
        a, c = q - np.roll(q, 1, 0), np.roll(q, -1, 0) - q
        la, lc = np.hypot(*a.T), np.hypot(*c.T)
        s = np.degrees(np.abs(np.arcsin(np.clip((a[:, 0] * c[:, 1] - a[:, 1] * c[:, 0]) / np.maximum(la * lc, 1e-9), -1, 1))))
        zn = np.sign(a[:, 0] * c[:, 1] - a[:, 1] * c[:, 0]) * ((a * c).sum(1) > 0) * (s > .8) * (s < 40)
        obl = ((np.roll(zn, 1) == zn) | (np.roll(zn, -1) == zn)) & (zn != 0)
        k = (s > .8) & (s < 5) & (la > 1.) & (lc > 1.) & ((a * c).sum(1) > 0) & ~obl
        k &= la * lc / np.maximum(la + lc, 1e-9) * np.sin(np.radians(s)) > .1
        zub = (la > .05) & (la < .2) & (np.roll(la, 1) > 1.) & (lc > 1.)
        for i in np.flatnonzero(k | zub):
            z_ += 1
            Z.nalez("zvlněný obrys domu", *q[i], s[i], "lom %.1f°" % s[i] if k[i] else "zub %.0f cm" % (la[i] * 100))
    Z.mira("lomů a zubů na km obrysu", 1000 * z_ / n, "", "0")


def obrys():
    """Poloha stěn proti měření: kde v řezu napříč stěnou padá povrch ze střechy na zem, v modelu a ve výškovém modelu povrchu.

    Řezy jsou po půl metru podél stěny, platí jejich medián; strom u zdi posune měření ven a rozprostře ho, takové stěny se nepočítají."""
    from scipy.ndimage import map_coordinates
    H, M = _povrch(), _model()
    M = np.where(M < -900, cv2.resize(np.asarray(S.H, np.float32), M.shape[::-1], interpolation=cv2.INTER_LINEAR), M)      # mimo domy terén
    e = np.arange(-3., 3.01, .125)
    rez = lambda R, x, z: map_coordinates(R, [(z - Z0) * 2 - .5, (x - X0) * 2 - .5], order=1, mode="nearest")

    def hrana(p):                                        # první průchod polovinou výšky od střechy ven
        k = np.flatnonzero((p[:-1] >= 0) & (p[1:] < 0))
        return e[k[0]] + .125 * p[k[0]] / (p[k[0]] - p[k[0] + 1]) if len(k) else np.nan
    lo = np.asarray(vystup("steny.pkl")["lodz"], float)
    tl = cKDTree(lo[:, [0, 2]])
    O, mimo = [], 0
    for b, W in _steny().items():
        for w in W:
            l, n, ex = w["sir"], np.asarray(w["n"], float), np.asarray(w["ex"], float)
            if l < 4 or b >= 900000:
                continue
            u = np.arange(w["u0"] + .75, w["u0"] + l - .7, .5)
            x, z = (ex[q] * u[:, None] + n[q] * (w["d"] + e[None]) for q in (0, 1))
            if not (X0 + 5 < x.mean() < HRANICE and Z0 + 5 < z.mean() < Z1 - 5):
                continue
            m, h = rez(M, x, z), rez(H, x, z)
            st, ze = np.median(m[:, :8]), np.median(m[:, -8:])
            if st - ze < 5 or abs(np.median(h[:, :8]) - st) > 1.5 or abs(np.median(h[:, -8:]) - ze) > 1.5:      # dvůr, přístavek nebo strom u zdi
                mimo += 1
                continue
            a, c = (np.array([hrana(r - (st + ze) / 2) for r in q]) for q in (m, h))
            d = c - a
            if np.isfinite(d).sum() < 5 or np.nanpercentile(d, 80) - np.nanpercentile(d, 20) > .8:
                mimo += 1
                continue
            d = float(np.nanmedian(d))
            p = np.c_[x[:, 24], z[:, 24]]
            if d > .6 and (tl.query(p)[0] < 1.2).mean() > .25:        # měření vidí kraj balkonů, ne zeď
                mimo += 1
                continue
            O.append((d, l, b, *p.mean(0), *n))
    O = np.array(O, float)
    d, l = O[:, 0], O[:, 1]
    A, m, q = np.c_[O[:, 5:7], np.ones(len(d))], np.abs(d) < 1.2, np.sqrt(l)
    c = np.linalg.lstsq(A[m] * q[m, None], d[m] * q[m], rcond=None)[0]       # měření je celé posunuté a o kousek širší (přesah atik, mřížka 0,5 m)
    d = np.abs(d - A @ c)
    for v, (_, w, b, x, z, *n) in zip(d, O):
        if v > 1:
            Z.nalez("stěna jinde než v měření", x, z, v, "o %.1f m, šířka %.0f m, dům %d" % (v, w, b), tuple(n))
    Z.mira("posun měření vůči zaměření", float(np.hypot(*c[:2])), " m")
    Z.mira("stěn porovnaných", len(d))
    Z.mira("stěn zakrytých stromem nebo přístavkem", mimo)
    Z.mira("poloha stěny proti měření, medián", float(np.median(d)), " m", "< 0,25")
    Z.mira("stěn do 0,5 m od měření", 100 * l[d < .5].sum() / l.sum(), " % délky", "na mezi přesnosti měření")
    Z.mira("stěn do 1 m od měření", 100 * l[d < 1].sum() / l.sum(), " % délky", "> 95")


def main():
    vse = dict(obrys=obrys, chybi=chybi, navic=navic, mosty=mosty, strechy=strechy, tvar=tvar, balkony=balkony, patra=patra, okna=okna, dominanty=dominanty, fasady=fasady, odstiny=odstiny, schodiste=schodiste, pudorys=pudorys)
    for k in sys.argv[1:] or vse:
        vse[k]()
    Z.uloz(8)


if __name__ == "__main__":
    main()
