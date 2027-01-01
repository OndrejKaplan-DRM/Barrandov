"""Vchody podle adresních míst RÚIAN: stěna, předložené schody z technické mapy, výška prahu, čísla domů.

Výstup: web/data/vchody.json, dvere.pkl (místa ve fasádě bez oken).
"""
import json
import os
import pickle
import re
from collections import defaultdict

import numpy as np
import shapely
from shapely import STRtree

import pristupy
from budovy import W_, zem
from plochy import cary
from budovy import Otvory
from spolecne import DATA, O, OUT, T, X0, X1, Z0, Z1, uloz, vystup


class Cesta:
    """Jak daleko a jak těžko se k místu u domu dá dojít z ulice: kolem domů, mimo ploty, branou a radši po dlažbě."""

    def __init__(self):
        S = vystup("plochy.pkl")
        self.P, self.D = np.array([s[2] for s in S], object), np.array([s[0] for s in S])
        self.t = STRtree(self.P)
        pl, _ = cary({61209: "", 61210: "", 61422: "", 81422: ""})
        self.pl = STRtree(np.array([l for l in pl if l.length > .2], object))
        self.br = STRtree([shapely.LineString([g["a"], g["b"]]) for g in pristupy.brany_z_mapy()])
        self.ter = pristupy.Teren()

    def pole(self, c, dosah=40., krok=.5):
        """Funkce bod → cena cesty v metrech od nejbližší ulice nebo chodníku (None, když v dosahu žádná není)."""
        if not (X0 + dosah < c[0] < X1 - dosah and Z0 + dosah < c[1] < Z1 - dosah):
            return None
        C, cil, _, o = pristupy.okno(np.asarray(c, float), self.t, self.P, self.D, self.pl, self.br, self.ter, dosah, krok)
        z = np.argwhere(cil)
        if not len(z):
            return None
        A = pristupy.MCP_Geometric(C, fully_connected=True).find_costs(z[::max(1, len(z) // 900)])[0] * krok

        def f(q):
            i, j = np.clip(((np.asarray(q) - o) / krok).astype(int), 1, len(A) - 2)
            return float(min(A[j - 1:j + 2, i - 1:i + 2].min(), 60.))
        return f


def vedlejsi(I, a, L, ex, n, st, cesta, hotove):
    """Domy bez adresy (haly, školy, obchody, provozní stavby) mají taky dveře: ve stěně, kam se dá z ulice dojít nejsnáz.

    Vrátí [(stěna, poloha, druh)]; čísla popisná takové dveře nemají."""
    D = cesta.P[cesta.D == "dum"]
    H = STRtree(shapely.points(np.array(hotove, float).reshape(-1, 2)))
    out = []
    for g in D:
        if g.area < 45 or not (X0 + 45 < g.centroid.x < 1300 and Z0 + 45 < g.centroid.y < Z1 - 45) or len(H.query(g, predicate="dwithin", distance=1.8)):
            continue
        x0, z0, x1, z1 = g.bounds
        R = float(np.clip(max(x1 - x0, z1 - z0) / 2 + 18, 30, 95))
        c = np.array([(x0 + x1) / 2, (z0 + z1) / 2])
        jde = cesta.pole(c, R)
        if jde is None:
            continue
        best = None
        for i in st.query(g.buffer(.6), predicate="intersects"):
            if L[i] < 2.4 or not g.buffer(.5).contains(shapely.Point(*(a[i] + ex[i] * L[i] / 2 - n[i] * .2))):
                continue
            for u in np.linspace(1.1, L[i] - 1.1, max(1, min(9, int(L[i] / 6)))) if L[i] > 3 else (L[i] / 2,):
                q = a[i] + ex[i] * u
                if len(cesta.t.query(shapely.Point(*(q + n[i] * .9)), predicate="within")) and any(cesta.D[k] == "dum" for k in cesta.t.query(shapely.Point(*(q + n[i] * .9)), predicate="within")):
                    continue
                sc = jde(q + n[i] * 1.) + 2.5 * abs(u / L[i] - .5) - min(L[i], 30) * .05
                if best is None or sc < best[0]:
                    best = (sc, i, float(u))
        if best is None or best[0] > 58:
            continue
        _, i, u = best
        out.append((i, u, 2 if g.area > 260 or I[i]["y1"] - I[i]["g"] > 4.6 else 1))
    return out


def main():
    B = vystup("budovy.pkl")
    cesta = Cesta()
    I = [w for w in B["info"] if w["sir"] > 1.7 and w["y1"] - w["g"] > 2.35 and w.get("y0", -999) < w["g"] + 1.2]      # stěna nad střechou nižší části domu na zem nedosáhne
    ex, n = np.array([w["ex"] for w in I]), np.array([w["n"] for w in I])
    d, u0, L = np.array([w["d"] for w in I]), np.array([w["u0"] for w in I]), np.array([w["sir"] for w in I])
    a = ex * u0[:, None] + n * d[:, None]               # levý kraj stěny
    st = STRtree(shapely.linestrings(np.stack([a, a + ex * L[:, None]], 1)))
    S = vystup("plochy0.pkl")
    OT = Otvory()
    pr = np.array([s[2] for s in S if s[0] == "stavba" and .6 < s[2].area < 32], object)
    tp = STRtree(pr)
    sl, _ = cary({60407: "", 60408: ""})
    ts = STRtree(sl)
    tr = np.load(OUT + "trida.npy", mmap_mode="r")
    pev = {T[k] + 1 for k in ("chodnik", "zpevnena", "stavba", "parkoviste", "vozovka")}

    def trida(x, z):
        i, j = int((x - X0) * 2), int((z - Z0) * 2)
        return tr[j, i] if 0 <= i < tr.shape[1] and 0 <= j < tr.shape[0] else 0
    R = pickle.load(open(DATA + "ruian_adresy.pkl", "rb"))
    adr, videno = [], set()
    for r in R:
        q, g = r["attributes"], r.get("geometry")
        if not g:
            continue
        x, z = g["x"] - O[0], O[1] - g["y"]
        if not (X0 + 5 < x < X1 - 5 and Z0 + 5 < z < Z1 - 5):
            continue
        m = re.match(r"(.*?) ?(\d+)(?:/(\d+\w?))?, ([^,]+), \d+ ", q["adresa"])
        if not m or q["adresa"] in videno:
            continue
        videno.add(q["adresa"])
        adr.append((x, z, m.group(1).replace("č.p.", "").strip() or m.group(4), m.group(2), m.group(3) or "", m.group(4)))
    def zapusteni(i, u):
        """Vede poloha u do výklenku nebo podloubí? → (hloubka k zadní stěně, střed dveří, číslo)."""
        for x0, x1, _, j in OT.useky(ex[i], n[i], u0[i], u0[i] + L[i], d[i], cisla=True):
            v = OT.V[j]
            if v["druh"] not in ("vyklenek", "podloubi") or not x0 - .6 < u + u0[i] < x1 + .6 or x1 - x0 < 1.1:
                continue
            uu = float(np.clip(u + u0[i], x0 + .85, x1 - .85)) if x1 - x0 > 1.8 else (x0 + x1) / 2
            q = ex[i] * uu + n[i] * d[i]
            r = shapely.intersection(shapely.LineString([q + n[i] * .4, q - n[i] * 9]), v["plocha"])
            r = [g for g in shapely.get_parts(r) if g.geom_type == "LineString" and shapely.distance(g, shapely.Point(*q)) < .7]
            if r:
                D = float(max(((q - c) @ n[i]) for g in r for c in shapely.get_coordinates(g)))
                if .3 < D < 8:
                    return D, uu - u0[i], j
        return None
    out, dv = [], defaultdict(list)
    obs = defaultdict(list)
    bez = se_schody = 0
    zap = defaultdict(int)
    for x, z, ul, cp, co, cast in adr:
        p = np.array([x, z])
        k = st.query(shapely.Point(x, z).buffer(17))
        best = None
        jde = cesta.pole(p) if len(k) and min(I[i]["y1"] - I[i]["g"] for i in k) < 10 else None
        for i in k:
            u = float(np.clip((p - a[i]) @ ex[i], .9, L[i] - .9)) if L[i] > 1.9 else L[i] / 2
            zp = zapusteni(i, u)
            for x0, x1, _ in () if zp else OT.useky(ex[i], n[i], u0[i], u0[i] + L[i], d[i]):   # v otvoru průchodu dveře nejsou: nejbližší místo vedle
                if x0 - .95 < u + u0[i] < x1 + .95:
                    m = [v - u0[i] for v in (x0 - 1., x1 + 1.) if .9 < v - u0[i] < L[i] - .9]
                    u = min(m, key=lambda v: abs(v - u)) if m else None
                    break
            if u is None:
                continue
            if zp:
                u = zp[1]
            q = a[i] + ex[i] * u
            dist = float(np.hypot(*(q - p)))
            if dist > 16:
                continue
            w = I[i]
            sc = dist - 3 * (zp is not None)
            por = None
            for j in tp.query(shapely.Point(*q).buffer(4.2)):
                c = np.array(pr[j].centroid.coords[0])
                uc = float((c - a[i]) @ ex[i])
                od = float((c - a[i]) @ n[i])
                if .1 < od < 3.4 and .7 < uc < L[i] - .7 and shapely.distance(pr[j], shapely.Point(*(a[i] + ex[i] * uc))) < .35:
                    por = (j, uc, od)
                    sc -= 3.2
                    u = uc
                    break
            for o in w["okna"]:
                c = (o[0] + o[1]) / 2
                if o[4] == 3 and abs(c - u) < 2.6:
                    sc -= 2.
                    if por is None or abs(c - u) < 1.4:
                        u = c
                    break
            q = a[i] + ex[i] * u
            f = q + n[i] * 1.8
            f2 = q + n[i] * 4.5
            sc -= (1.8 if trida(*f) in pev else 0) + (.8 if trida(*f2) in pev else 0)
            if trida(*(q + n[i] * .8)) == T["dum"] + 1:
                sc += 30
            if jde and w["y1"] - w["g"] < 10:            # rodinný dům: dveře spíš tam, kam se dá od branky dojít
                sc += .12 * jde(q + n[i] * 1.)
            if any(abs(v[0] - q[0]) + abs(v[1] - q[1]) < 3.2 for v in obs[w["b"]]):
                sc += 6
            zp = zapusteni(i, u)
            if best is None or sc < best[0]:
                best = (sc, i, u, q, por, zp)
        if best is None or best[0] > 14:
            bez += 1
            continue
        _, i, u, q, por, zp = best
        w = I[i]
        vys = w["y1"] - w["g"]
        typ = 0 if vys > 9 else 1
        g = float(zem(*(q + n[i] * 1.2))) + .12
        stup = 0
        hl, sv = 1.2, 1.9 if typ == 0 else 1.2
        if por:
            pp = pr[por[0]]
            c = shapely.get_coordinates(pp)
            hl = float(np.clip(((c - q) @ n[i]).max(), .8, 3.6))
            sv = float(np.clip(np.ptp((c - q) @ ex[i]), 1.2, 3.4))
            g = float(zem(*(q + n[i] * (hl + .5)))) + .12
            r = 0
            v = set()
            for j in ts.query(pp, predicate="intersects"):
                c = shapely.get_coordinates(sl[j])
                e = c[-1] - c[0]
                le = np.hypot(*e)
                if le > .7 and abs(e @ ex[i]) / le > .9:
                    v.add(round(float((c.mean(0) - q) @ n[i]) / .12))
            r = max(0, len(v) - 1)
            stup = int(np.clip(r, 0, 9))
            se_schody += stup > 0
        prah = g + stup * .155
        if prah + 2.3 > w["y1"]:
            prah, stup = g, 0
        obs[w["b"]].append(q)
        if zp and typ == 0 and (por or .7 < zp[0] < 1.3):       # panelák: podesta a stříška před stěnou, dveře o kus vzadu
            typ, hl = 3, zp[0]
        elif zp:                                                # dveře v zadní stěně podloubí nebo výklenku
            typ, q, prah, stup, hl = 2, q - n[i] * (zp[0] - .02), OT.V[zp[2]]["pata"], 0, zp[0]
            v = OT.V[zp[2]]
            prah = max(prah, float(zem(*(q + n[i] * .5))) + (.12 if v["povrch"] == "chodnik" else 0.))
        zap[typ] += 1
        out.append([round(float(q[0]), 2), round(float(q[1]), 2), round(prah, 2), round(float(np.arctan2(n[i][0], n[i][1])), 3), typ, cp, co, ul, int(w["b"]), stup, round(hl, 2), round(sv, 2), cast])
        dv[w["b"], w["pid"]].append((round(u, 2), 1.3 if typ in (0, 3) else .75, round(w["y1"] - prah - (2.95 if typ in (0, 3) else 2.45), 2)))
    V2 = vedlejsi(I, a, L, ex, n, st, cesta, [o[:2] for o in out])
    for i, u, typ in V2:
        w, q = I[i], a[i] + ex[i] * u
        prah = float(zem(*(q + n[i] * 1.2))) + .12
        if prah + 2.3 > w["y1"]:
            continue
        out.append([round(float(q[0]), 2), round(float(q[1]), 2), round(prah, 2), round(float(np.arctan2(n[i][0], n[i][1])), 3), typ, "", "", out[0][7], int(w["b"]), 0, 1.2, 1.9 if typ == 2 else 1.2, out[0][12]])
        dv[w["b"], w["pid"]].append((round(u, 2), 1.3 if typ == 2 else .75, round(w["y1"] - prah - 2.45, 2)))
    print("domů bez adresy, které dostaly dveře:", len(V2))
    UL = sorted({o[7] for o in out})
    C = sorted({o[12] for o in out})
    V = [o[:7] + [UL.index(o[7]), o[8], o[9], o[10], o[11], C.index(o[12])] for o in out]
    json.dump(dict(ulice=UL, casti=C, v=V), open(W_ + "vchody.json", "w"), ensure_ascii=False, separators=(",", ":"))
    uloz("dvere.pkl", {(I_["b"], round(I_["u0"], 1), round(I_["d"], 1)): dv[I_["b"], I_["pid"]] for I_ in I if (I_["b"], I_["pid"]) in dv})
    print("adres", len(adr), "vchodů", len(out), "se schody", se_schody, "bez stěny", bez, "druhy", dict(zap), "části", C, os.path.getsize(W_ + "vchody.json") // 1024, "kB")


if __name__ == "__main__":
    main()
