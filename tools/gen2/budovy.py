"""Domy pro aplikaci: čistá geometrie stěn a střech + tabulky fasád (okna, lodžie, barvy).

A = domy sídliště s rozvržením ze snímků (fasady3, barvy), B = ostatní domy z 3D modelu, C = nové domy jen podle půdorysu.
Výstup: web/data/domy.bin, domy.json; budovy.pkl pro další kroky (vchody, balkony, stíny).
"""
import glob
import json
import os
import pickle
import struct
import sys
import time
from collections import defaultdict

import cv2
import numpy as np
import shapely
from shapely import STRtree

sys.path.insert(0, "/home/claude/barrandov/gen")
import walls  # noqa: E402

import rady  # noqa: E402
from budovy0 import dle_pudorysu, nacti_vse, orientuj, pudorys  # noqa: E402
import domy_dnes  # noqa: E402
import zastavba  # noqa: E402
from druh_stavby import Druhy  # noqa: E402
from volne_prizemi import steny_uzlu  # noqa: E402
from spolecne import BUNKA, DATA, O, OUT, X0, X1, Z0, Z1, nacti, rucni_fasady, uloz, vystup  # noqa: E402

W_ = "/home/claude/barrandov/web/data/"
NOVY = .3                                                    # omítka novostavby: bez větracích otvorů pod atikou
STYL = {"omitka": 0, "panel": 1, "cihla": 2, "plech": 3, "drevo": 4, "dvere": 5, "vrata": 6, "vyloha": 7}
DRUH = {"stena": 0, "plocha": 1, "taska": 2, "plech": 3, "atika": 4, "hladka": 5}
H = np.load(OUT + "vyska.npy", mmap_mode="r")
RNG = np.random.RandomState(7)


RUCNI = dict(pasy=(.30, .30, .285), zebra=(.20, .13, .10))   # základní barva (lineární) staveb s ruční fasádou
TMAVE = {332675}                                         # novostavby, které jsou tmavé doopravdy (ověřeno na uličních snímcích)


def zem(x, z):
    a = np.clip(np.asarray(x, float) - X0 - .5, 0, H.shape[1] - 1.001)
    b = np.clip(np.asarray(z, float) - Z0 - .5, 0, H.shape[0] - 1.001)
    i, j = a.astype(int), b.astype(int)
    f, g = a - i, b - j
    return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g


class Tab:
    """Tabulky pro shader."""

    def __init__(self):
        self.P, self.I, self.B, self.C, self.pal, self.npan = [], [], [], [], [], 0
        self.nb = self.nc = 0
        self.klic = {}

    def barva(self, c):
        c = np.clip(np.asarray(c, float), .004, .95)
        k = tuple(np.round(np.log(c) * 14).astype(int))
        if k not in self.klic:
            self.klic[k] = len(self.pal)
            self.pal.append(c)
        return self.klic[k]

    def panel(self, W, V, P, yp, nk, styl, okna, pole=None, zakl=(.6, .6, .6), spary=()):
        """okna: [x0, x1, dole, výška, druh, hloubka, příčky, posun, maska, rám, výplň]; pole: indexy palety (řádky × pásky 0,3 m)."""
        n = int(np.ceil(W / .1)) + 1
        b = np.zeros(n, np.uint8)
        for s in spary:
            if 0 <= int(s / .1) < n:
                b[int(s / .1)] = 255
        sklo = 0.
        for q, o in enumerate(okna[:250]):
            b[max(0, int(np.floor(o[0] / .1 + 1e-6))):min(n, int(np.ceil(o[1] / .1 - 1e-6)))] = q + 1
            sklo += (o[1] - o[0]) * o[3] * bin(int(o[8])).count("1") * (.85 if o[4] != 1 else .35)
        i0 = len(self.I)
        for o in okna[:250]:
            m = int(o[8])
            self.I.append([o[0], o[1], o[2], o[3], o[4], o[5], o[6], o[7], m & 65535, m >> 16, o[9], o[10]])
        if pole is None:
            pole = np.array([[self.barva(zakl)]], int)
            nx, nr = 0, 0
            pr = np.asarray(zakl, float)
        else:
            nx, nr = pole.shape[1], pole.shape[0]
            pr = np.array(self.pal)[pole].mean((0, 1))
        self.P.append([P, yp, W, V, i0, len(okna[:250]), self.nb, nk, self.nc, nx, nr, styl, *pr, min(.8, sklo / max(W * V, .1))])
        self.B.append(b)
        self.nb += n
        self.C.append(pole.astype(np.int32).ravel())
        self.nc += pole.size
        self.npan += 1
        return self.npan - 1


class Sit:
    """Vrcholy buňky: x, y, z, panel/barva | podél, dolů | normála, druh."""

    def __init__(self):
        self.v, self.f, self.n, self.i, self.k = [], [], [], [], 0

    def pridej(self, xyz, uv, n, druh, pid, tri):
        m = len(xyz)
        self.v.append(np.c_[xyz, np.full(m, pid)])
        self.f.append(uv)
        self.n.append(np.c_[np.broadcast_to(n, (m, 3)), np.full(m, druh)])
        self.i.append(np.asarray(tri).reshape(-1) + self.k)
        self.k += m


def troj(p):
    """Triangulace polygonu s dírami (GEOS): body a trojúhelníky lícem vzhůru."""
    p = shapely.set_precision(p, .002)
    if p.is_empty or p.area < 1e-3:
        return None
    t = shapely.get_parts(shapely.constrained_delaunay_triangles(p))
    t = t[shapely.area(t) > 1e-5]
    if not len(t):
        return None
    a = shapely.get_coordinates(t).reshape(-1, 4, 2)[:, :3]
    ar = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1])
    a[ar > 0] = a[ar > 0][:, ::-1]                      # x doprava, z dolů: lícem vzhůru
    P, inv = np.unique(a.reshape(-1, 2).round(4), axis=0, return_inverse=True)
    return P, inv.reshape(-1, 3)


# --- B, C: rozvržení podle druhu domu -------------------------------------------------
OMITKY = np.array([[.74, .72, .66], [.70, .62, .46], [.62, .60, .55], [.66, .52, .38], [.58, .62, .50], [.70, .55, .46], [.78, .76, .72], [.72, .68, .52], [.50, .47, .43], [.55, .60, .62], [.74, .70, .60], [.66, .64, .60]])


def pricky(w, h):
    """Dělení okna: počet křídel."""
    return 1 if w <= .95 else 2 if w <= 1.95 else 3 if w <= 3.2 else 4


def radky(V, rada, lo=2.35):
    """Podlaží stěny ve společné řadě domu: rada = (výška podlaží, hloubka některé podlahy pod horní hranou stěny). Vrací P, yp, nk."""
    P, f = max(rada[0], 2.2), rada[1]
    yp = f % P
    while yp < lo:
        yp += P
    return P, yp, max(1, int((V + .45 - yp) // P) + 1)


def obecny(W, V, druh, r, patra=None, rada=None):
    """Okna běžného domu: pravidelné osy, podlaží podle výšky. Vrací P, yp, nk, okna."""
    if druh in ("rd", "chata"):
        P = 2.9 if V < 9 else 3.0
        nk = max(1, int((V + .5) // P)) if patra is None else max(1, min(patra, int((V + .9) // 2.6) or 1))
        P = min(P, max(2.5, (V + .25) / nk)) if V < nk * P else P
        yp = V - (nk - 1) * P - min(.35, max(0, V - nk * P * .97))
        yp = max(yp, 2.35)
        sir, vys, dole, osa = (1.2, 1.35, .95, 3.0) if r.rand() < .55 else (1.5, 1.5, .85, 3.4)
        if druh == "chata":
            sir, vys, osa = .9, 1., 2.8
    elif druh == "cinzovni":
        nk = patra or max(1, int(round(V / 3.4)))
        P = min(3.6, V / max(nk, 1))
        yp = min(P + .25, V)
        sir, vys, dole, osa = 1.15, 1.9, .85, 2.5
    elif druh == "bytovy":
        nk = patra or max(1, int(round(V / 2.95)))
        P = max(2.7, min(3.1, V / max(nk, 1)))
        yp = min(P + .3, V)
        sir, vys, dole, osa = (1.5, 1.5, .9, 3.0)
    elif druh == "skola":
        nk = max(1, int(round(V / 3.5)))
        P = V / nk
        yp = P
        sir, vys, dole, osa = 2.4, 1.9, .9, 3.0
    elif druh == "kancelar":
        nk = max(1, int(round(V / 3.4)))
        P = V / nk
        yp = P
        sir, vys, dole, osa = 2.1, 1.7, .9, 2.7
    elif druh == "hala" and V > 5.4 and W > 14 and r.rand() < .45:       # pásová okna pod střechou
        P, yp, nk = V, V, 1
        sir, vys, dole, osa = 3.2, .95, V - 2.05, 4.3
    else:
        return max(V, 2.5), V, 1, []
    if rada and V > 2.6 and druh != "hala":
        P, yp, nk = radky(V, rada)
    if W < sir + .9 or V < 2.3:
        return P, yp, nk, []
    n = max(1, int((W - .7) // osa))
    if W > 3 * osa and r.rand() < .25 and druh == "rd":
        n -= 1
    x = W * (np.arange(n) + .5) / n
    if druh == "rd" and n > 1:
        x = x + r.uniform(-.25, .25, n)
    m = (1 << nk) - 1
    o = []
    for q in x:
        w = sir if druh != "rd" or r.rand() < .8 else r.choice([.6, .9, 1.8])
        o.append([q - w / 2, q + w / 2, dole, vys, 0, .14, pricky(w, vys), 0., m, 0, 0])
    return P, yp, nk, o


def raz_noveho(r, T, hlavni, namesti=False):
    """Barvy a rytmus jednoho nového domu (stejné pro všechny jeho stěny)."""
    dop = np.array([[.115, .118, .125], [.27, .275, .28], [.30, .105, .065], [.36, .33, .27], [.20, .13, .085]][r.randint(5)])
    return dict(zaklad=T.barva(hlavni), doplnek=T.barva(dop), zabradli=T.barva([[.07, .072, .077], [.20, .205, .21], [.42, .44, .45]][r.randint(3)]), sokl=T.barva([.21, .205, .20] if not namesti else [.215, .080, .048]),
                lodzie=r.uniform(.26, .44), vypln=r.rand() < .6, pruhy=int(r.randint(1, 4)) if r.rand() < .22 else 0, okno=r.choice([1.5, 1.8, 2.1]), krok=r.uniform(3.0, 3.7), posun=r.choice([0., .45, .6, .9]), francouzske=r.rand() < .45, obchod=namesti)


def novy(W, V, r, patra, S, rada=None):
    """Fasáda bytového domu z posledních let: tmavé rámy, okna v nepravidelném rytmu po patrech, sloupce lodžií, barevné výplně mezi okny.

    S = barvy domu (základ, doplněk, zábradlí) a sklon k lodžiím. Vrací P, yp, nk, okna, pole barev."""
    nk = max(1, int(round(V / 3.05))) if not patra else max(1, min(patra, int((V + .6) // 2.75)))
    P = float(np.clip(V / nk, 2.85, 3.25))
    yp = float(np.clip(V - (nk - 1) * P, 2.75, P + .7))
    if rada and V > 2.9:
        P, yp, nk = radky(V, rada, 2.7)
    pole = np.full((2 * nk + 2, max(1, int(np.ceil(W / .3)))), S["zaklad"], int)
    O_, m = [], (1 << nk) - 1
    sud = sum(1 << k for k in range(0, nk, 2))
    prz = 1 << (nk - 1)                                  # přízemí
    if W < 2.4:
        return P, yp, nk, O_, pole
    n = max(1, int((W - .5) // S["krok"]))
    kr = W / n
    lod = r.rand(n) < S["lodzie"] if W > 7 and nk > 1 else np.zeros(n, bool)
    lod[1:] &= ~lod[:-1]                                 # lodžie nejsou v sousedních osách
    for i in range(n):
        c = (i + .5) * kr
        if lod[i]:
            w = min(kr - .5, 3.4)
            O_.append([c - w / 2, c + w / 2, 0., 2.45, 1, 1.35, 0, 0., m & ~prz, 0, S["zabradli"]])
            if not S["obchod"]:
                O_.append([c - .9, c + .9, .9, 1.45, 0, .16, 2, 0., prz, 2, 0])
            continue
        w = min(S["okno"] if i % 3 != 1 else .9, kr - .9)
        fr = S["francouzske"] and i % 2 == 0
        d = S["posun"] if w > 1.2 and kr - w - .9 > S["posun"] else 0.
        dolni, v_ = (.10, 2.25) if fr else (.85, 1.5)
        for ms, a in ((sud, -d / 2), (m & ~sud, d / 2)) if d else ((m, 0.),):
            if S["obchod"]:
                ms &= ~prz
            O_.append([c + a - w / 2, c + a + w / 2, dolni, v_, 0, .17, 1 if w < 1 else 2, 0., ms, 2, 0])
            if S["vypln"] and w > 1.2:
                q = .6 if not d else d
                a0 = c + a + w / 2 if a <= 0 else c + a - w / 2 - q
                for k in range(nk):
                    if ms >> k & 1:
                        pole[2 * k, max(0, int(round(a0 / .3))):int(round((a0 + q) / .3))] = S["doplnek"]
    if S["obchod"] and W > 5:                            # obchody v přízemí: velké výlohy v rezavém obkladu
        for i in range(n):
            O_.append([(i + .5) * kr - min(1.35, kr / 2 - .25), (i + .5) * kr + min(1.35, kr / 2 - .25), .12, 2.45, 0, .22, 2, 0., prz, 2, 0])
        pole[2 * nk - 3:] = S["sokl"]
    if S["pruhy"]:                                       # vodorovné pásy v úrovni oken
        for k in range(nk):
            if (k + S["pruhy"]) % 3 == 0:
                pole[2 * k + 1] = S["doplnek"]
    pole[2 * nk - 1:] = S["sokl"]
    return P, yp, nk, O_, pole


class Otvory:
    """Volná přízemí (průchody, podloubí, výklenky z tools/uzly): kde se ze stěny vyřízne otvor."""

    def __init__(self):
        with open(OUT + "uzly/reseni.pkl", "rb") as f:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
            self.V = pickle.load(f)["pruchody"]
        self.t = STRtree([v["plocha"] for v in self.V])
        self.n = 0
        self.Z = []                                       # vyříznuté otvory pro ostění (stavby_uzly.py)

    def useky(self, ex, nv, u0, u1, d, zapis=False, cisla=False):
        """[(od, do, strop)] podél stěny; ex směr, nv normála ven, d vzdálenost roviny. cisla: skutečné kraje a číslo průchodu."""
        nej = []
        for o in (.35, .8):
            q = [ex * u + nv * (d - o) for u in (u0, u1)]
            l = shapely.LineString(q)
            for j in self.t.query(l, predicate="intersects"):
                for g in shapely.get_parts(shapely.intersection(l, self.V[j]["plocha"].buffer(.04, join_style="mitre"))):
                    if g.geom_type == "LineString" and g.length > .45:
                        a = np.sort(shapely.get_coordinates(g) @ ex)
                        if not any(z == j and min(a[1], b1) - max(a[0], b0) > .5 * (a[1] - a[0]) for b0, b1, _, z in nej):
                            nej.append((a[0], a[1], self.V[j]["strop"], j))
        if cisla:
            return nej
        if zapis:
            self.Z += [(j, np.asarray(ex).tolist(), np.asarray(nv).tolist(), d, a, b, u0, u1, s) for a, b, s, j in nej]
        return [(a if a > u0 + .12 else u0 - 1, b if b < u1 - .12 else u1 + 1, s) for a, b, s, _ in nej]

    def v_otvoru(self, x, z, y):
        """Leží podlaha lodžie níž než strop volného přízemí, u jehož hrany stojí?"""
        return any(y < self.V[j]["strop"] + .25 for j in self.t.query(shapely.Point(x, z), predicate="dwithin", distance=.7))

    def vyrizni(self, t, ex, nv, U):
        """Trojúhelníky stěny bez otvorů."""
        d = float(np.mean(t[..., 0] * nv[0] + t[..., 2] * nv[1]))
        a = np.stack([t[..., 0] * ex[0] + t[..., 2] * ex[1], t[..., 1]], -1)
        P = shapely.union_all(shapely.make_valid(shapely.polygons(np.concatenate([a, a[:, :1]], 1))), grid_size=.002)
        P = shapely.multipolygons([q for q in shapely.get_parts(P) if q.geom_type == "Polygon" and q.area > 1e-4])
        P = shapely.difference(P, shapely.union_all([shapely.box(x0, -999, x1, s) for x0, x1, s in U]), grid_size=.002)
        T = [q for p in shapely.get_parts(P) if p.geom_type == "Polygon" and p.area > .01 for q in shapely.get_parts(shapely.constrained_delaunay_triangles(p))]
        self.n += 1
        if not T:
            return np.zeros((0, 3, 3))
        c = shapely.get_coordinates(T).reshape(-1, 4, 2)[:, :3]
        return np.stack([c[..., 0] * ex[0] + nv[0] * d, c[..., 1], c[..., 0] * ex[1] + nv[1] * d], -1)


STENY = []                                               # stěny v souřadnicích fasády pro vývoz do Unrealu (tools/unreal/export_svet2.py)


def main():
    t0 = time.time()
    OT = Otvory()
    T = Tab()
    for c in ([.62, .62, .60], [.20, .12, .07], [.10, .10, .105], [.42, .42, .42], [.30, .30, .29], [.55, .56, .57], [.24, .10, .06], [.72, .72, .70]):
        T.barva(c)                                      # 0 bílý rám, 1 hnědé dřevo, 2 antracit, 3 pozink, 4 betonový sokl, 5 hliník, 6 kabřinec, 7 bílý plech
    S = vystup("plochy0.pkl")
    dumy = np.array([s[2] for s in S if s[0] == "dum"], object)
    td = STRtree(dumy)
    B, A = nacti_vse()
    fas, bar = vystup("fasady3.pkl"), vystup("barvy.pkl")
    dvere = {}
    for jm in ("dvere.pkl", "vrata.pkl"):                # z předchozího běhu (vchody2.py, drobne.py): kde jsou dveře a vrata, není okno
        if os.path.exists(OUT + jm):
            for kl, v in vystup(jm).items():
                dvere[kl] = dvere.get(kl, []) + v
    typ_b = defaultdict(dict)
    for (b, i), r in fas.items():
        typ_b[b][i] = r
    ids_a = {int(f.split("/")[-1][:-4]) for f in glob.glob(DATA + "fas/*.pkl")}
    # půdorysy všech 3D domů
    D = {}
    for k, q in B.items():
        t = np.stack([q[..., 0] - O[0], q[..., 2] - 300, O[1] - q[..., 1]], -1)
        p = pudorys(t)
        c = t.reshape(-1, 3)
        if p.is_empty or p.area < 3 or c[:, 0].min() < X0 + 2 or c[:, 0].max() > X1 - 2 or c[:, 2].min() < Z0 + 2 or c[:, 2].max() > Z1 - 2:
            continue
        a = A.get(k)
        D[k] = dict(p=p, ymax=float(c[:, 1].max()), at=(a[0][0] if a else {}))
    print("3D domů", len(D), "%.0f s" % (time.time() - t0), flush=True)
    ids = list(D)
    P3 = np.array([D[k]["p"] for k in ids], object)
    t3 = STRtree(P3)
    # zbourané: na půdorysu, který technická mapa nezná, dnes nic nestojí (sama mapa nestačí: chybí v ní 180 stojících hal, kůlen a novostaveb)
    pryc, mimo = set(), 0
    Hp, Tp = domy_dnes.povrch()
    for n, k in enumerate(ids):
        j = td.query(P3[n], predicate="intersects")
        s = shapely.area(shapely.intersection(dumy[j], P3[n])).sum() if len(j) else 0
        if s < .35 * P3[n].area and k not in typ_b and not 800000 <= k < 900000:   # díly z měření už ověřené jsou
            if domy_dnes.vyska_nad_zemi(P3[n], Hp, Tp) < 1.8:
                pryc.add(k)
            else:
                mimo += 1
    del Hp, Tp
    print("zbourané", len(pryc), "stojí, i když je mapa nezná", mimo)
    # velké stavby podle uličních snímků: barva bez oken, zbytek dodá velke.py; garáže s parkovištěm na střeše jsou součást terénu
    rucni, strecha_g = {}, []
    for _, druh_f, g in rucni_fasady():
        for n in t3.query(g, predicate="intersects"):
            if shapely.intersection(g, P3[n]).area > .5 * P3[n].area:
                if druh_f == "strecha":
                    pryc.add(ids[n])
                else:
                    rucni[ids[n]] = RUCNI[druh_f]
        if druh_f == "strecha":
            strecha_g.append(g)
    strecha_g = shapely.union_all(strecha_g).buffer(.5)
    print("zbourané nebo změněné", len(pryc), "ruční fasády", len(rucni), flush=True)
    Y = np.array([D[k]["ymax"] for k in ids])

    def soused(x, z, y, k0):
        """Stojí v bodě jiný dům aspoň tak vysoký?"""
        j = t3.query(shapely.Point(x, z), predicate="within")
        return any(ids[q] != k0 and ids[q] not in pryc and Y[q] > y for q in j)
    cell = defaultdict(Sit)
    info, lodz = [], []
    strechy = []                                        # ploché střechy ke spojení mezi sekcemi

    orto_cache = {}

    def barva_strechy(p):
        """Barva střechy z ortofota (medián osluněné části)."""
        x0, z0, x1, z1 = p.bounds
        if "o" not in orto_cache:
            orto_cache["o"] = np.load(OUT + "orto_04.npy", mmap_mode="r")
        im = orto_cache["o"]                             # 0,4 m na bod, počátek −1843,2 / −1228,8
        a0, b0 = int((x0 + 1843.2) * 2.5), int((z0 + 1228.8) * 2.5)
        a1, b1 = int((x1 + 1843.2) * 2.5) + 2, int((z1 + 1228.8) * 2.5) + 2
        if a0 < 0 or b0 < 0 or a1 > im.shape[1] or b1 > im.shape[0]:
            return None
        im = np.asarray(im[b0:b1, a0:a1])
        o = (-1843.2 + a0 * .4, -1228.8 + b0 * .4)
        m = np.zeros(im.shape[:2], np.uint8)
        for q in shapely.get_parts(p.buffer(-.4)):
            if q.geom_type == "Polygon" and not q.is_empty:
                cv2.fillPoly(m, [np.round((np.asarray(q.exterior.coords)[:, :2] - o) * 2.5).astype(np.int32)], 1)
        if m.sum() < 6:
            return None
        v = im[m > 0].astype(np.float32)[:, ::-1] / 255
        v = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
        l = v.mean(1)
        return np.median(v[l > np.percentile(l, 40)], 0) * .8

    def stena(si, b, w, n3, ex, u0, sv, pid, styl_druh=0):
        t = w                                           # (n,3,3) scéna
        q = t.reshape(-1, 3)
        x = q[:, 0] * ex[0] + q[:, 2] * ex[1] - u0
        uv = np.c_[x, sv - q[:, 1]]
        # sjednotit vrcholy a orientaci
        a = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) @ np.array(n3)
        I = np.arange(len(q)).reshape(-1, 3)
        I[a < 0] = I[a < 0][:, ::-1]
        kl = np.round(np.c_[q, uv], 3)
        u, inv = np.unique(kl, axis=0, return_inverse=True)
        si.pridej(u[:, :3], u[:, 3:5], n3, DRUH["stena"], pid, inv.reshape(-1)[I])
        STENY.append((pid, int(b), np.float32(ex), np.float32([n3[0], n3[2]]), float(u0), float(sv), float(np.mean(q[:, 0] * n3[0] + q[:, 2] * n3[2])), np.float32(uv).reshape(-1, 3, 2)))

    ndum, vzhled, druhy_fasad = 0, {}, {}                                 # vzhled domu pro stěny volného přízemí (volne_prizemi.py)
    DR = Druhy()
    roky = {**vystup("ruian_rok.pkl"), **zastavba.domy()[2]}                       # {dům: (rok dokončení, podlaží, bytů)} z RÚIAN
    novych = 0
    for n, k in enumerate(ids):
        if k in pryc:
            continue
        d = D[k]
        p = d["p"]
        c = p.centroid
        ci = (int(c.x // BUNKA), int(c.y // BUNKA))
        si = cell[ci]
        r = np.random.RandomState(k % 2**31)
        kod = d["at"].get("KOD_label") or ""
        q = B[k] if k in ids_a else dle_pudorysu(orientuj(B[k])[0], p)    # stěny modelu mimo sídliště míří většinou dovnitř
        # roviny skládat blízko počátku: v souřadnicích UTM (5,5 milionu m) dá odchylka normály 0,0001 rozdíl vzdálenosti půl kilometru
        # a jedna stěna se rozpadne na trojúhelníky (vlastní okna, trhlina u země)
        po = np.array([*q.reshape(-1, 3)[:, :2].mean(0), 0.])
        zd, stT, stN = walls.planes(q - po)
        zd = [z for w in zd for z in walls.split_runs(w)]
        for z in zd:
            z["tri"] = z["tri"] + po
        stT = stT + po
        T3 = lambda t: np.stack([t[..., 0] - O[0], t[..., 2] - 300, O[1] - t[..., 1]], -1)
        vyska_d = float(q[..., 2].max() - q[..., 2].min())
        je_a = k in typ_b and k in bar
        if k in ids_a:
            zd = pickle.load(open(DATA + "fas/%d.pkl" % k, "rb"))["walls"]
        if je_a:
            J, pal = bar[k]
            pi = np.array([T.barva(x_) for x_ in pal])
            pl = np.bincount(np.concatenate([x_.ravel() for x_ in J.values()]), minlength=len(pal))
            hlavni = pal[pl.argmax()]
            ch = np.abs(np.log(hlavni) - np.log(hlavni).mean()).max()
            lum = hlavni @ [.2126, .7152, .0722]
            styl = STYL["panel"] if ch < .20 and .10 < lum < .40 and vyska_d > 13 else STYL["omitka"]
        else:
            hlavni = OMITKY[r.randint(len(OMITKY))] * r.uniform(.9, 1.05)
            styl = STYL["omitka"]
        druh = DR(kod, p, vyska_d, None if 800000 <= k < 900000 else d["at"].get("POCET_PODLAZI"))[0]        # u domů z měření je počet podlaží jen odhad z výšky
        if druh == "market":
            hlavni, styl = np.array([[.68, .69, .70], [.60, .60, .58], [.52, .54, .56]][r.randint(3)]) * r.uniform(.95, 1.05), STYL["plech"]
        elif druh in ("hala", "bouda"):
            hlavni = np.array([[.55, .56, .57], [.42, .45, .47], [.60, .58, .52], [.35, .30, .24]][r.randint(4)]) * r.uniform(.85, 1.1)
            styl = STYL["plech"] if druh == "hala" and p.area > 200 else STYL["omitka"]
        patra = d["at"].get("POCET_PODLAZI")
        rok = (roky.get(k) or (None,))[0]
        je_novy = druh in ("bytovy", "cinzovni") and vyska_d > 9 and (rok is not None and (rok >= 2012 or rok >= 1998 and not je_a) or rok is None and not je_a and vyska_d > 14)
        if je_novy:
            novych += 1
            if not je_a:
                hlavni = np.array([[.70, .68, .63], [.62, .56, .46], [.72, .71, .69], [.66, .62, .48], [.58, .57, .55]][r.randint(5)]) * r.uniform(.94, 1.04)
            else:
                # tmavý odečet zesvětlit jen tehdy, když je tmavá celá paleta (podexponovaný snímek), ne skutečně tmavý dům
                dole = .05 if k in TMAVE or (pal @ [.2126, .7152, .0722]).max() > .4 else .46
                hlavni = np.clip(hlavni / max(hlavni.max(), 1e-3) * np.clip(hlavni.max(), dole, .72), .05, .74)
            STD = raz_noveho(r, T, hlavni, np.hypot(c.x + 1100, c.y - 330) < 95)
            styl = NOVY
        if k in rucni:
            druh, hlavni, styl, je_a, je_novy = "rucni", np.array(rucni[k]), STYL["omitka"], False, False
        ndum += 1
        druhy_fasad[k] = (druh, bool(je_a or druh == "rucni"), p)
        mx = T.barva(hlavni)
        vzhled[k] = (hlavni, styl, STD if je_novy else None)
        # stropy v jedné rovině kolem celého domu: řadu udává největší stěna, u domu složeného z hmot společná podlaha přízemí
        rada = (d["at"]["VYSKA_PATRA"], d["at"]["PODLAHA"]) if "VYSKA_PATRA" in d["at"] else None
        if rada is None and (je_novy or druh in ("rd", "chata", "cinzovni", "bytovy", "skola", "kancelar")):
            H_ = [(np.ptp(q_[..., 0] * w["ex"][0] - q_[..., 2] * w["ex"][1]) * np.ptp(q_[..., 1]), float(q_[..., 1].max()), q_) for w in zd for q_ in (T3(w["tri"]),)]
            if H_:
                _, y1, q_ = max(H_, key=lambda a: a[0])
                V_ = y1 - float(np.min(zem(q_[..., 0].ravel(), q_[..., 2].ravel())))
                P, yp = (novy(9., V_, np.random.RandomState(k % 2**31), None, STD) if je_novy else obecny(9., V_, druh, np.random.RandomState(k % 2**31), patra))[:2]
                rada = (P, y1 - yp) if P > 2.2 else None      # stěna pod dnešním terénem patra neurčuje
        OD_ = {i: typ_b[k][i] for i in range(len(zd)) if i in typ_b[k]} if je_a else {}
        spol = rady.podlaha(OD_, {i: float(T3(zd[i]["tri"])[..., 1].max()) for i in OD_}) if OD_ else None
        for iw, w in enumerate(zd):
            t = T3(w["tri"])
            n3 = np.array([w["n"][0], 0., -w["n"][1]])
            ex = np.array([w["ex"][0], -w["ex"][1]])
            u = t[..., 0] * ex[0] + t[..., 2] * ex[1]
            u0, u1 = float(u.min()), float(u.max())
            y0, y1 = float(t[..., 1].min()), float(t[..., 1].max())
            sir, vys = u1 - u0, y1 - y0
            if sir < .05 or vys < .05:
                continue
            m = ex * (u0 + u1) / 2 + np.array([n3[0], n3[2]]) * float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2]))
            f = typ_b[k].get(iw) if je_a else None
            if f is not None and spol:
                f = rady.srovnej(f, y1, spol)           # řady oken a stropy sousedních stěn v jedné rovině
            if f is None and all(soused(m[0] + n3[0] * .7 + ex[0] * s, m[1] + n3[2] * .7 + ex[1] * s, y1 - .8, k) for s in (-sir * .3, 0, sir * .3)):
                continue                                # společná zeď se sousedem
            # spodek protáhnout pod terén
            g = float(np.min(zem(m[0] + ex[0] * np.linspace(-.5, .5, 5) * sir, m[1] + ex[1] * np.linspace(-.5, .5, 5) * sir)))
            if y0 > g - .6 and y0 < g + 3 and sir > .4:
                t = t.copy()
                t[..., 1] = np.where(t[..., 1] < y0 + .05, g - .8, t[..., 1])
                y0 = g - .8
            dd = float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2]))
            dvr = dvere.get((k, round(u0, 1), round(dd, 1)), ())
            if je_novy:
                P, yp, nk, O_, pole = novy(sir, y1 - g, np.random.RandomState((k * 31 + iw) % 2**31), None, STD, rada and (rada[0], y1 - rada[1]))
                ds = float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2]))
                O_ = [o for o in O_ if not soused(*(ex * (u0 + (o[0] + o[1]) / 2) + np.array([n3[0], n3[2]]) * (ds + .9)), y1 - 1.5, k)]
                for o in [o for o in O_ if o[4] == 1]:
                    for kk in range(nk):
                        fl = yp + kk * P
                        if fl > y1 - g - 1.6 or fl < 2.3:
                            o[8] &= ~(1 << kk)
                        if o[8] >> kk & 1:
                            b2 = ex * (u0 + (o[0] + o[1]) / 2) + np.array([n3[0], n3[2]]) * ds
                            lodz.append([b2[0], y1 - fl, b2[1], float(np.arctan2(n3[0], n3[2])), o[1] - o[0], .75 if (iw + int(o[0])) % 3 == 0 else 0., o[10], (k * 7 + iw) % 97])
                nad_zemi(O_, yp, P, y1, m, ex, sir)
                O_ = [o for o in O_ if o[8]]
                bez_oken(O_, dvr, yp, P)
                O_.sort(key=lambda o: o[0])
                pid = T.panel(sir, y1 - y0, P, yp, nk, styl, O_, pole)
                info.append(dict(b=k, w=iw, pid=pid, u0=u0, ex=ex.tolist(), n=[n3[0], n3[2]], d=ds, y1=y1, g=g, sir=sir, P=P, yp=yp, nk=nk, A=int(je_a), okna=[o[:9] for o in O_]))
            elif f is not None and iw in J and (f["okna"] or f["lod"] or sir > 3):
                P, yp, nk, par = f["P"], f["yp"], f["nk"], f["par"]
                pole = pi[J[iw]]
                O_ = []
                zeme = y1 - g                           # hloubka terénu pod horní hranou
                # patra, kde okna většinou chybějí, jsou opravdu bez oken; jinak doplnit
                for o in f["okna"]:
                    mk = 0
                    vid = [q_ for q_, v_ in zip(o["m"], o["vid"]) if v_ > .55 and q_ >= 0]
                    vet = np.mean([q_ > 1.5 for q_ in vid]) if vid else 1.
                    for kk in range(nk):
                        s = yp + kk * P - par + o["r"]
                        if s - o["h"] < .05 or s > zeme - .35:
                            continue
                        jist = o["vid"][kk] > .7 and o["m"][kk] < 1.12 and o["m"][kk] >= 0
                        if jist and vet < .45 and f["sila"] < 12:
                            continue
                        mk |= 1 << kk
                    if mk:
                        O_.append([max(.05, o["x0"]), min(sir - .05, o["x1"]), par - o["r"], o["h"], 3 if abs(o["r"]) > .5 else 0, .16, pricky(o["x1"] - o["x0"], o["h"]), 0., mk, 0, 0])
                        if O_[-1][2] < 0 or O_[-1][2] + o["h"] > P:     # okno přes hranici patra: posunout počítání pater
                            s = O_[-1][2]
                            O_[-1][7] = -s + .9 if s < 0 else -(s - .9)
                            O_[-1][2] = .9
                            O_[-1][8] = posun_masky(O_[-1], yp, P, nk, par, o, zeme)
                for l in f["lod"]:
                    mk = 0
                    for kk in range(nk):
                        fl = yp + kk * P
                        if fl < 2.2 or fl > zeme + .3:
                            continue
                        mk |= 1 << kk
                    if mk:
                        zb = l.get("zab")
                        zi = T.barva(np.clip(zb, .05, .8)) if zb is not None else 5
                        pr = float(np.clip(l["hi"], 0, .9)) if l["hi"] > .2 else 0.
                        O_.append([max(.02, l["x0"]), min(sir - .02, l["x1"]), 0., 2.52, 1, 1.25, 0, 0., mk, 0, zi])
                        for kk in range(nk):
                            if mk >> kk & 1:
                                xl = (l["x0"] + l["x1"]) / 2
                                b2 = ex * (u0 + xl) + np.array([n3[0], n3[2]]) * float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2]))
                                lodz.append([b2[0], y1 - yp - kk * P, b2[1], float(np.arctan2(n3[0], n3[2])), min(sir, l["x1"]) - max(0, l["x0"]), pr, zi, (k * 7 + iw) % 97])
                nad_zemi(O_, yp, P, y1, m, ex, sir)
                bez_oken(O_, dvr, yp, P)
                O_.sort(key=lambda o: o[0])
                sp = [(a_[1] + b_[0]) / 2 for a_, b_ in zip(O_[:-1], O_[1:]) if b_[0] - a_[1] > .5] if styl == 1 else []
                if styl == 1 and not O_:
                    sp = list(np.arange(3.6, sir - 1, 3.6))
                pid = T.panel(sir, y1 - y0, P, yp, nk, styl, O_, pole, spary=sp)
                info.append(dict(b=k, w=iw, pid=pid, u0=u0, ex=ex.tolist(), n=[n3[0], n3[2]], d=float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2])), y1=y1, g=g, sir=sir, P=P, yp=yp, nk=nk, A=1, okna=[o[:9] for o in O_]))
            else:
                dr = druh if not je_a else "slepa"
                P, yp, nk, O_ = obecny(sir, y1 - g, dr, r, patra, rada and (rada[0], y1 - rada[1]))
                hl = [o for o in O_ if not soused(*(ex * (u0 + (o[0] + o[1]) / 2) + np.array([n3[0], n3[2]]) * (float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2])) + .9)), y1 - 1.5, k)]
                nad_zemi(hl, yp, P, y1, m, ex, sir)
                bez_oken(hl, dvr, yp, P)
                pid = T.panel(sir, y1 - y0, P, yp, nk, styl, hl, None, zakl=hlavni)
                info.append(dict(b=k, w=iw, pid=pid, u0=u0, ex=ex.tolist(), n=[n3[0], n3[2]], d=float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2])), y1=y1, g=g, sir=sir, P=P, yp=yp, nk=nk, A=int(je_a), okna=[o[:9] for o in hl]))
            U = OT.useky(ex, np.array([n3[0], n3[2]]), u0, u1, float(np.mean(t[..., 0] * n3[0] + t[..., 2] * n3[2])), True) if sir > .6 and y0 < g + 2 else ()
            if U:
                t = OT.vyrizni(t, ex, np.array([n3[0], n3[2]]), U)
                if not len(t):
                    continue
            stena(si, k, t, n3, ex, u0, y1, pid)
        # střechy
        if len(stT):
            t = T3(stT)
            nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            l = np.linalg.norm(nn, axis=1)
            t, nn = t[l > 1e-6], (nn / np.maximum(l, 1e-9)[:, None])[l > 1e-6]
            nn[nn[:, 1] < 0] *= -1
            rov = nn[:, 1] > .985
            if rov.any():
                yy = np.round(t[rov].mean(1)[:, 1] / .12).astype(int)
                for h in np.unique(yy):
                    q_ = t[rov][yy == h]
                    pp = shapely.union_all(np.array([shapely.Polygon(x_[:, [0, 2]]).buffer(0) for x_ in q_], object), grid_size=.005)
                    for g_ in shapely.get_parts(pp):
                        if g_.geom_type == "Polygon" and g_.area > .05:
                            strechy.append(dict(p=g_, y=float(q_[..., 1].mean()), b=k, c=ci, a=je_a or p.area > 220 or druh in ("bytovy", "hala", "market", "skola", "kancelar"), hl=mx))
            if (~rov).any():
                q_ = t[~rov]
                m_ = nn[~rov]
                bs = barva_strechy(p)
                if bs is None:
                    bs = np.array([.22, .11, .08]) * r.uniform(.8, 1.1)
                cerv = bs[0] > 1.25 * bs[2]
                ci_ = T.barva(np.clip(bs, .03, .6))
                for x_, nv in zip(q_, m_):
                    e = np.array([nv[2], 0, -nv[0]])     # podél okapu
                    e = e / max(np.linalg.norm(e), 1e-9)
                    s = np.cross(nv, e)
                    uv = np.c_[x_ @ e, x_ @ s] % 200
                    uv = np.c_[x_ @ e, x_ @ s]
                    uv -= np.floor(uv.min(0))
                    o = np.dot(np.cross(x_[1] - x_[0], x_[2] - x_[0]), nv) < 0
                    si.pridej(x_, uv, nv, DRUH["taska"] if cerv and nv[1] < .97 else DRUH["plech"], ci_, [[0, 2, 1]] if o else [[0, 1, 2]])
    print("domy", ndum, "panelů", T.npan, "%.0f s" % (time.time() - t0), flush=True)
    # C: nové domy bez 3D modelu
    dmp = np.load(DATA + "vysky_dmp_05m.npy", mmap_mode="r")
    nov, novostavby = 0, []
    for p in dumy:
        if p.area < 9 or strecha_g.contains(p.centroid) or not (X0 + 3 < p.bounds[0] and p.bounds[2] < X1 - 3 and Z0 + 3 < p.bounds[1] and p.bounds[3] < Z1 - 3):
            continue
        j = t3.query(p, predicate="intersects")
        j = [q for q in j if ids[q] not in pryc]
        if j and shapely.area(shapely.intersection(P3[j], p)).sum() > .3 * p.area:
            continue
        x0, z0, x1, z1 = p.bounds
        i0, i1, j0, j1 = int((x0 + 2304) * 2), int((x1 + 2304) * 2) + 1, int((z0 + 1792) * 2), int((z1 + 1792) * 2) + 1
        v = np.asarray(dmp[j0:j1, i0:i1]) - 300
        m = np.zeros(v.shape, np.uint8)
        cv2.fillPoly(m, [np.round((np.asarray(p.buffer(-.5).exterior.coords if p.buffer(-.5).geom_type == "Polygon" and not p.buffer(-.5).is_empty else p.exterior.coords) + (2304, 1792)) * 2 - (i0, j0)).astype(np.int32)], 1)
        if not m.any():
            continue
        c = p.centroid
        g = float(np.min(zem(np.asarray(p.exterior.coords)[:, 0], np.asarray(p.exterior.coords)[:, 1])))
        h = float(np.percentile(v[m > 0], 80))
        if h - g < 2.2:
            h = g + (2.7 if p.area < 60 else 3.6)       # postaveno po snímkování: aspoň přízemí
        r = np.random.RandomState(int(abs(c.x * 13 + c.y * 7)) % 2**31)
        velky = p.area > 240 and h - g > 7
        druh = "bytovy" if velky else "rd" if p.area > 55 and h - g > 3.2 else "garaz"
        hlavni = (np.array([[.78, .77, .74], [.62, .61, .58], [.72, .66, .55]][r.randint(3)]) if velky else OMITKY[r.randint(len(OMITKY))]) * r.uniform(.92, 1.04)
        STD = raz_noveho(r, T, hlavni, np.hypot(c.x + 1100, c.y - 330) < 95) if velky else None
        vzhled[950000 + nov] = (hlavni, STYL["omitka"], STD)
        novostavby.append((950000 + nov, p))
        ci = (int(c.x // BUNKA), int(c.y // BUNKA))
        si = cell[ci]
        q = p.simplify(.05)
        k = 950000 + nov
        nov += 1
        for rr in [q.exterior, *q.interiors]:
            cc = np.asarray(rr.coords)
            if (rr is q.exterior) != (shapely.Polygon(rr).exterior.is_ccw):
                cc = cc[::-1]                            # v souřadnicích x, z (z dolů) ven doprava
            for a, b in zip(cc[:-1], cc[1:]):
                e = b - a
                L = float(np.hypot(*e))
                if L < .08:
                    continue
                e = e / L
                nv = np.array([e[1], -e[0]])
                mm = (a + b) / 2 + nv * .3
                if shapely.contains_xy(q, mm[0], mm[1]):
                    nv = -nv
                ex = np.array([nv[1], -nv[0]])            # doprava při pohledu zvenku (x, z)
                pa, pb = (a, b) if (b - a) @ ex > 0 else (b, a)
                u0 = float(pa @ ex)
                if velky:
                    P, yp, nk, O_, pole = novy(L, h - g, r, None, STD)
                    for o in [o for o in O_ if o[4] == 1]:
                        for kk in range(nk):
                            if o[8] >> kk & 1:
                                b2 = ex * (u0 + (o[0] + o[1]) / 2) + nv * float(pa @ nv)
                                lodz.append([b2[0], h - yp - kk * P, b2[1], float(np.arctan2(nv[0], nv[1])), o[1] - o[0], .8 if int(o[0]) % 3 == 0 else 0., o[10], (k * 7 + int(L)) % 97])
                    O_.sort(key=lambda o: o[0])
                    pid = T.panel(L, h - g + .8, P, yp, nk, NOVY, O_, pole)
                else:
                    P, yp, nk, O_ = obecny(L, h - g, druh, r)
                    nad_zemi(O_, yp, P, h, (a + b) / 2, ex, L)
                    pid = T.panel(L, h - g + .8, P, yp, nk, 0, O_, None, zakl=hlavni)
                xyz = np.array([[pa[0], h, pa[1]], [pb[0], h, pb[1]], [pb[0], g - .8, pb[1]], [pa[0], g - .8, pa[1]]])
                U = OT.useky(ex, nv, u0, u0 + L, float(pa @ nv), True) if L > .6 else ()
                if U:
                    t = OT.vyrizni(xyz[[[0, 2, 1], [0, 3, 2]]], ex, nv, U)
                    if len(t):
                        stena(si, k, t, [nv[0], 0, nv[1]], ex, u0, h, pid)
                else:
                    r4 = np.array([[0, 0], [L, 0], [L, h - g + .8], [0, h - g + .8]])
                    si.pridej(xyz, r4, [nv[0], 0, nv[1]], DRUH["stena"], pid, [[0, 2, 1], [0, 3, 2]])
                    STENY.append((pid, int(k), np.float32(ex), np.float32(nv), u0, float(h), float(pa @ nv), np.float32(r4[[[0, 2, 1], [0, 3, 2]]])))
                info.append(dict(b=k, w=0, pid=pid, u0=u0, ex=ex.tolist(), n=nv.tolist(), d=float(pa @ nv), y1=h, g=g, sir=L, P=P, yp=yp, nk=nk, A=0, okna=[o[:9] for o in O_]))
        strechy.append(dict(p=q, y=h, b=k, c=ci, a=p.area > 60, hl=T.barva(hlavni)))
    print("stěn s otvorem v přízemí", OT.n)
    ids_v = ids + [k for k, _ in novostavby]
    P_v = np.array(list(P3) + [p for _, p in novostavby], object)
    hotove = steny_uzlu(OT, T, cell, STENY, vzhled, DRUH, NOVY, BUNKA, (ids_v, P_v, STRtree(P_v)))
    print("volná přízemí se stěnami domu", len(hotove), "z", len(OT.V))
    uloz("otvory.pkl", dict(otvory=OT.Z, steny=hotove))
    pred = len(lodz)
    lz = np.array(lodz)
    nad = lz[:, 1] > zem(lz[:, 0] + np.sin(lz[:, 3]) * 1.2, lz[:, 2] + np.cos(lz[:, 3]) * 1.2) - .3
    lodz = [l for l, q in zip(lodz, nad) if q and not OT.v_otvoru(l[0], l[2], l[1])]
    print("lodžií v otvorech a pod zemí", pred - len(lodz))
    print("nové domy", nov, "panelů", T.npan, flush=True)
    # ploché střechy: atika jen po obvodu celku, ne mezi sekcemi
    SP = np.array([s["p"] for s in strechy], object)
    st = STRtree(SP)
    otec = list(range(len(SP)))

    def kor(a):
        while otec[a] != a:
            otec[a] = otec[otec[a]]
            a = otec[a]
        return a
    qi, qj = st.query(SP, predicate="dwithin", distance=.06)
    for a, b in zip(qi, qj):
        if a < b and abs(strechy[a]["y"] - strechy[b]["y"]) < .3 and strechy[a]["a"] and strechy[b]["a"]:
            otec[kor(a)] = kor(b)
    G = defaultdict(list)
    for a in range(len(SP)):
        G[kor(a)].append(a)
    natik = 0
    print("spojování střech", len(SP), "celků", len(G), "%.0f s" % (time.time() - t0), flush=True)
    for gi_, g in enumerate(G.values()):
        if gi_ % 1000 == 0:
            print(gi_, "%.0f s" % (time.time() - t0), flush=True)
        cel = shapely.union_all(np.array([SP[a].buffer(.04, join_style="mitre") for a in g], object)).buffer(-.04, join_style="mitre")
        vel = cel.area > 45 and strechy[g[0]]["a"]
        vnitr = cel.buffer(-.30, join_style="mitre") if vel else None
        for a in g:
            s = strechy[a]
            si = cell[s["c"]]
            bs = barva_strechy(s["p"])
            if bs is None:
                bs = np.array([.24, .24, .235])
            bi = T.barva(np.clip(bs * .5 + np.mean(bs) * .5, .05, .55))
            if vel and not vnitr.is_empty:
                pv = s["p"].intersection(vnitr)
                kr = s["p"].difference(vnitr)
                q = troj(pv)
                sn = .42 if s["p"].area > 90 else .15
                if q:
                    si.pridej(np.c_[q[0][:, 0], np.full(len(q[0]), s["y"] - sn), q[0][:, 1]], q[0] - np.floor(q[0].min(0)), [0, 1, 0], DRUH["plocha"], bi, q[1])
                q = troj(kr)
                if q:
                    si.pridej(np.c_[q[0][:, 0], np.full(len(q[0]), s["y"]), q[0][:, 1]], q[0] - np.floor(q[0].min(0)), [0, 1, 0], DRUH["atika"], 5 if s["a"] else 3, q[1])
                # vnitřní líc atiky
                hr = s["p"].intersection(shapely.boundary(vnitr))
                for ls in shapely.get_parts(shapely.line_merge(hr) if hr.geom_type in ("MultiLineString", "GeometryCollection") and not hr.is_empty and any(x_.geom_type == "LineString" for x_ in shapely.get_parts(hr)) else hr):
                    if ls.geom_type != "LineString":
                        continue
                    cc = np.asarray(ls.coords)
                    for a_, b_ in zip(cc[:-1], cc[1:]):
                        e = b_ - a_
                        L = float(np.hypot(*e))
                        if L < .05:
                            continue
                        nv = np.array([e[1], -e[0]]) / L
                        mm = (a_ + b_) / 2 + nv * .05
                        if not shapely.contains_xy(vnitr, mm[0], mm[1]):
                            nv = -nv
                        xyz = np.array([[a_[0], s["y"], a_[1]], [b_[0], s["y"], b_[1]], [b_[0], s["y"] - sn, b_[1]], [a_[0], s["y"] - sn, a_[1]]])
                        o = np.cross(xyz[1] - xyz[0], xyz[2] - xyz[0]) @ [nv[0], 0, nv[1]] > 0
                        si.pridej(xyz, np.array([[0, 0], [L, 0], [L, sn], [0, sn]]), [nv[0], 0, nv[1]], DRUH["hladka"], bi, [[0, 1, 2], [0, 2, 3]] if o else [[0, 2, 1], [0, 3, 2]])
                natik += 1
            else:
                q = troj(s["p"])
                if q:
                    si.pridej(np.c_[q[0][:, 0], np.full(len(q[0]), s["y"]), q[0][:, 1]], q[0] - np.floor(q[0].min(0)), [0, 1, 0], DRUH["plocha"], bi, q[1])
    print("střechy", len(strechy), "s atikou", natik, "%.0f s" % (time.time() - t0), flush=True)
    uloz("druhy_fasad.pkl", druhy_fasad)                 # druh stavby pro vrata hal a vchody obchodů (drobne.py)
    uloz("budovy.pkl", dict(info=info, lodz=np.array(lodz, np.float32), pal=np.array(T.pal), strechy=[(s["p"], s["y"], s["b"], s["a"]) for s in strechy]))
    vyvoz(T, cell, lodz)
    print("hotovo %.0f s" % (time.time() - t0))


def bez_oken(O_, dvr, yp, P):
    """Vyřadí okna, která by byla v místě dveří."""
    for u, h, y in dvr:
        for o in O_:
            if o[0] < u + h and o[1] > u - h:
                for kk in range(31):
                    if o[8] >> kk & 1 and yp + o[7] + kk * P - o[2] > y:
                        o[8] &= ~(1 << kk)


def nad_zemi(O_, yp, P, y1, m, ex, sir):
    """Vyřadí okna a lodžie, které by ve svahu ležely pod terénem (výška země se bere v místě okna, ne nejnižší u domu)."""
    if not O_:
        return
    u = np.array([(o[0] + o[1]) / 2 - sir / 2 for o in O_])
    g = zem(m[0] + ex[0] * u, m[1] + ex[1] * u)
    for o, gg in zip(O_, g):
        for kk in range(31):
            if o[8] >> kk & 1:
                spodek = y1 - (yp + o[7] + kk * P - o[2])
                if spodek < gg + (.3 if o[4] != 1 else -.25):
                    o[8] &= ~(1 << kk)


def posun_masky(o, yp, P, nk, par, zdroj, zeme):
    """Maska pater pro okno, jehož řada je posunutá o o[7] metrů dolů."""
    m = 0
    for kk in range(31):
        s = yp + o[7] + kk * P - o[2]                    # parapet kk-té řady (dolů od horní hrany)
        if s - o[3] < .05 or s > zeme - .5:
            continue
        m |= 1 << kk
    return m


def vyvoz(T, cell, lodz):
    """Binární soubor: tabulky + geometrie buněk."""
    uloz("steny.pkl", dict(steny=STENY, P=np.array(T.P, np.float32), I=np.array(T.I, np.float32), C=np.concatenate(T.C).astype(np.uint16), pal=np.array(T.pal, np.float32), lodz=np.array(lodz, np.float32)))
    pal = np.array(T.pal, np.float32)
    # paleta na nejvýš 1024 barev (index 16 bitů)
    o = b""
    adr = {}

    def blok(jm, a):
        nonlocal o
        while len(o) % 4:
            o += b"\0"
        adr[jm] = [len(o), int(a.size)]
        o += a.tobytes()
    blok("P", np.array(T.P, np.float32).ravel())
    blok("I", np.array(T.I, np.float32).ravel())
    blok("B", np.concatenate(T.B))
    blok("C", np.concatenate(T.C).astype(np.uint16))
    blok("pal", pal.ravel())
    blok("L", np.array(lodz, np.float32).ravel())
    B = []
    for (i, j), s in sorted(cell.items()):
        if not s.k:
            continue
        v, f, n, I = np.concatenate(s.v), np.concatenate(s.f), np.concatenate(s.n), np.concatenate(s.i)
        q = np.c_[(v[:, 0] - i * BUNKA + 100) * 200, (v[:, 1] + 163.84) * 200, (v[:, 2] - j * BUNKA + 100) * 200, v[:, 3]]
        q = np.round(q).astype(np.int64)
        assert q.min() >= 0 and q.max() < 65536, (i, j, q.min(0), q.max(0))
        uv = np.clip(np.round(f * 250), 0, 65535).astype(np.uint16)
        nn = np.round(np.c_[n[:, :3] * 127, n[:, 3]]).astype(np.int8)
        while len(o) % 4:
            o += b"\0"
        od = len(o)
        o += q.astype(np.uint16).tobytes() + uv.tobytes() + nn.tobytes()
        wide = len(v) > 65535
        o += I.astype(np.uint32 if wide else np.uint16).tobytes()
        B.append([i, j, od, len(v), len(I), int(wide), *[round(float(x), 2) for x in np.r_[v[:, :3].min(0), v[:, :3].max(0)]]])
    open(W_ + "domy.bin", "wb").write(o)
    json.dump(dict(t=adr, bunky=B, npan=T.npan, nit=len(T.I), nl=len(lodz)), open(W_ + "domy.json", "w"))
    print("domy.bin %.1f MB, vrcholů %d, trojúhelníků %d, barev %d, lodžií %d" % (len(o) / 1e6, sum(b[3] for b in B), sum(b[4] for b in B) // 3, len(pal), len(lodz)))


if __name__ == "__main__":
    main()
