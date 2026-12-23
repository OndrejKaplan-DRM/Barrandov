"""Fasády domů, které nemají rozvržení ze snímků: podlaží, okna, lodžie, barvy novostaveb a otvory volných přízemí."""
import os
import pickle
import sys

import numpy as np
import shapely
from shapely import STRtree

from spolecne import OUT, X0, Z0

H = np.load(OUT + "vyska.npy", mmap_mode="r")


def zem(x, z):
    a = np.clip(np.asarray(x, float) - X0 - .5, 0, H.shape[1] - 1.001)
    b = np.clip(np.asarray(z, float) - Z0 - .5, 0, H.shape[0] - 1.001)
    i, j = a.astype(int), b.astype(int)
    f, g = a - i, b - j
    return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g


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


def bez_prekryvu(O_):
    """Dvě čtení téže stěny občas dají okno přes okno: větší zůstane, menší zmizí v patrech, kde se kryjí. Dotyk do čtvrt metru se jen rozdělí."""
    R = sorted((o for o in O_ if o[8] and o[4] != 1), key=lambda o: -(o[1] - o[0]) * o[3] * bin(int(o[8])).count("1"))
    for i, a in enumerate(R):
        for b in R[i + 1:]:
            sp = int(a[8]) & int(b[8])
            px, py = min(a[1], b[1]) - max(a[0], b[0]), min(a[2] - a[7] + a[3], b[2] - b[7] + b[3]) - max(a[2] - a[7], b[2] - b[7])
            if not sp or px <= .02 or py <= .04:
                continue
            if px < .25 and b[1] - b[0] > px + .6:
                if b[0] < a[0]:
                    b[1] = a[0] - .1
                else:
                    b[0] = a[1] + .1
            else:
                b[8] = int(b[8]) & ~sp


def bez_oken(O_, dvr, yp, P):
    """Vyřadí okna, která by byla v místě dveří nebo přes jiné okno."""
    for u, h, y in dvr:
        for o in O_:
            if o[0] < u + h and o[1] > u - h:
                for kk in range(31):
                    if o[8] >> kk & 1 and yp + o[7] + kk * P - o[2] > y:
                        o[8] &= ~(1 << kk)
    bez_prekryvu(O_)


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
        if s - o[3] < .05 or s > zeme - .5 or not zdroj.get("patra", -1) >> max(kk + int(round(o[7] / P)), 0) & 1:
            continue
        m |= 1 << kk
    return m
