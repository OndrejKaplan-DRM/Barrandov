"""Čáry na zemi pro technickou mapu: vrstevnice, parcely, technická mapa, ulice, chráněná území, značené trasy → vykres_mapa.bin.

Výšky jim dá aplikace ze sítě terénu. Hodnoty po čarách: druh = číslo vrstvy (vrstvy.py), jistota 0–3; shora neviditelné čáry mají +128.
"""
import collections
import json
import sys

import contourpy
import numpy as np
import shapely
from scipy.ndimage import gaussian_filter
from shapely.geometry import LineString, MultiLineString

from vrstvy import ID
from vykres import DATA, DOPOCET, FOTKY, KATASTR, MERENO, O, OUT, X0, X1, Z0, Z1, Balik, Vysky, lomene, nacti, v_oblasti, vystup
import pickle

NEVID = 128                                              # shora neviditelné: vždy čárkovaně
# kód prvku technické mapy → vrstva, jistota
KODY = {71800: ("vozo", 0), 71810: ("vozo", 0 + NEVID), 81800: ("chod", 0), 81810: ("chod", 0 + NEVID), 60407: ("scho", 0), 60408: ("scho", 0), 60409: ("scho", 0 + NEVID),
        61209: ("plot", 0), 61210: ("plot", 0), 71210: ("plot", 0), 81210: ("plot", 0), 91210: ("plot", 0), 61422: ("oper", 0), 71422: ("oper", 0), 81422: ("oper", 0),
        61530: ("zabr", 0), 71522: ("zabr", 0), 91800: ("voda", 0), 91853: ("voda", 0), 91852: ("voda", 0 + NEVID), 91850: ("voda", 0 + NEVID), 96800: ("voda", 0),
        61423: ("drob", 0), 81214: ("drob", 0), 21802: ("drob", 0), 99810: ("ztop", FOTKY), 31800: ("dtmo", 0), 71425: ("most", 0), 71430: ("most", 0 + NEVID), 61810: ("podc", 0 + NEVID),
        42100: ("svah", 0), 42105: ("svah", 0), 42107: ("svah", 0), 42106: ("svah", DOPOCET), 42108: ("svah", DOPOCET), 55010: ("kole", 0), 51100: ("zele", 0),
        76430: ("tune", DOPOCET + NEVID), 76420: ("tune", 0), 71420: ("tune", 0), 71850: ("podc", 0 + NEVID)}


def xz(p):
    p = np.asarray(p, float)
    return np.c_[p[:, 0] - O[0], O[1] - p[:, 1]]


def kat(jm):
    with open(KATASTR + jm + ".pkl", "rb") as f:
        return pickle.load(f)


def rohy():
    """Síť terénu po 2 m přesně jako v aplikaci (vyska.bin)."""
    P = np.pad(np.load(OUT + "vyska.npy"), 1, mode="edge")
    return ((P[:-1, :-1] + P[1:, :-1] + P[:-1, 1:] + P[1:, 1:]) / 4)[::2, ::2]


def zjednodus(p, tol):
    return np.asarray(LineString(p).simplify(tol).coords)


def vrstevnice(cary):
    g = gaussian_filter(rohy(), 1.4)
    X, Z = np.arange(g.shape[1]) * 2 + X0, np.arange(g.shape[0]) * 2 + Z0
    C = contourpy.contour_generator(X, Z, g, name="serial", line_type="Separate")
    trida, dnes, puv = np.load(OUT + "trida.npy", mmap_mode="r"), Vysky("vyska.npy"), Vysky(DATA + "vysky_dmr_1m.npy", -2304., -1792.)
    zm = np.abs(dnes.h - (puv.h[256:256 + 2816, 256:256 + 4480] - 300)) > .8      # kde jsem terén upravila podle dnešní zástavby a mostů
    zm = gaussian_filter(zm.astype(np.float32), 2.) > .4
    print("terén upravený o víc než 0,8 m: %.1f ha" % (zm.sum() / 1e4))
    popis, n = [], 0
    for h in range(int(np.floor(g.min())), int(np.ceil(g.max())) + 1):
        pet = (h + 300) % 5 == 0
        for p in C.lines(h):
            if len(p) < 3 or np.hypot(*np.ptp(p, 0)) < (6 if pet else 9):
                continue
            i, j = np.clip((p[:, 0] - X0).astype(int), 0, 4479), np.clip((p[:, 1] - Z0).astype(int), 0, 2815)
            dum = np.isin(trida[j, i], (12, 18))         # uvnitř domu a stavby se vrstevnice přerušuje (třída + 1)
            z = zm[j, i]
            k = np.flatnonzero(np.diff(np.r_[-1, dum * 2 + (z & ~dum), 9]))
            for a, b in zip(k[:-1], k[1:]):
                if dum[a]:
                    continue
                q = p[max(0, a - 1):b + 1] if a and not dum[a - 1] else p[a:b + 1]
                if len(q) < 2:
                    continue
                q = zjednodus(q, .22)
                cary.append((ID["vrs5" if pet else "vrs1"], FOTKY if z[a] else DOPOCET, q))
                n += 1
                if pet:
                    d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
                    for s in np.arange(60, d[-1] - 30, 330):
                        e = np.array([[np.interp(s + t, d, q[:, m]) for m in (0, 1)] for t in (-9, 0, 9)])
                        r = np.hypot(*(e[2] - e[0]))
                        if r > 16.8:                     # rovný úsek, na kterém text leží
                            popis.append([*e[1], *((e[2] - e[0]) / r), h + 300])
    print("vrstevnic", n, "popisů", len(popis))
    return popis


def parcely(cary):
    P = kat("parcely")
    G, U = [], []
    for q in P:
        R = [xz(r) for r in q["geometry"].get("rings", ())]
        if not R:
            continue
        g = shapely.Polygon(R[0], [r for r in R[1:] if len(r) > 3]) if len(R[0]) > 3 else None
        if g is None or g.is_empty:
            continue
        c = g.envelope.centroid
        if not v_oblasti(*g.bounds[:2], 1500) and not v_oblasti(c.x, c.y):
            continue
        G.append(shapely.set_precision(g if g.is_valid else g.buffer(0), .01))
        U.append(q["attributes"])
    G = np.array(G, object)
    okno = shapely.box(X0, Z0, X1, Z1)
    k = shapely.intersects(G, okno)
    G, U = G[k], [u for u, v in zip(U, k) if v]
    L = shapely.line_merge(shapely.union_all(shapely.boundary(G)))
    for l in getattr(L, "geoms", [L]):
        cary.append((ID["parc"], MERENO, zjednodus(np.asarray(l.coords), .04)))
    T = shapely.intersection(G, okno)
    C = shapely.maximum_inscribed_circle(T, tolerance=.4)
    a = np.array([np.asarray(c.coords)[0] if not c.is_empty else (np.nan, np.nan) for c in C])
    r = shapely.length(C)
    print("parcel", len(G), "hraničních čar", len(getattr(L, "geoms", [L])))
    D = [[round(float(x), 1), round(float(z), 1), round(float(s), 1), u["cisloparcely"], int(u["druhpozemkukod"] or 0), int(u["zpusobyvyuzitipozemku"] or 0), int(u["vymeraparcely"] or 0), int(u["katastralniuzemi"])]
         for (x, z), s, u in zip(a, r, U) if np.isfinite(x)]
    return D, G, U


def technicka(cary):
    n = collections.Counter()
    vys = Vysky()
    for l in nacti("dtm/linie.pkl"):
        k = KODY.get(l["attributes"]["CTMTP_KOD"])
        if not k or k[0] not in ID:
            continue
        for p in l["geometry"].get("paths", ()):
            q = xz(p)
            if len(q) < 2 or not v_oblasti(q[:, 0], q[:, 1]).any():
                continue
            cary.append((ID[k[0]], k[1], q if len(q) < 3 else zjednodus(q, .03)))
            n[k[0]] += 1
            if l["attributes"]["CTMTP_KOD"] in (42105, 42106):          # hrana svahu: šrafy po spádu
                d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
                for i, s in enumerate(np.arange(1, d[-1], 2.5)):
                    c = np.array([np.interp(s, d, q[:, m]) for m in (0, 1)])
                    m = min(np.searchsorted(d, s), len(q) - 1)
                    e = q[m] - q[m - 1]
                    L = np.hypot(*e)
                    if L < 1e-6:
                        continue
                    v = np.array([-e[1], e[0]]) / L
                    if vys(*(c + v * 2.5)) > vys(*(c - v * 2.5)):
                        v = -v
                    cary.append((ID["svah"], k[1], np.array([c, c + v * (1.5 if i % 2 else 3.2)])))
    print("technická mapa", dict(n))
    return n


def znaceni(cary):
    """Vodorovné značení ze snímku 5 cm: tenké čáry osou, přechody a symboly obrysem."""
    n = 0
    for p in (q[1] for q in vystup("znaceni.pkl")):
        for g in getattr(p, "geoms", [p]):
            if g.geom_type != "Polygon" or g.area < .02:
                continue
            c = np.asarray(g.exterior.coords)[:-1]
            if 2 * g.area / g.exterior.length > .11:     # širší než asi 22 cm
                q = np.asarray(g.exterior.simplify(.04).coords)
            else:
                r = g.minimum_rotated_rectangle
                if r.geom_type == "Polygon" and g.area > .55 * r.area:
                    e = np.asarray(r.exterior.coords)[:4]
                    a = 0 if np.hypot(*(e[1] - e[0])) < np.hypot(*(e[2] - e[1])) else 1
                    q = np.array([(e[a] + e[a + 1]) / 2, (e[a + 2] + e[(a + 3) % 4]) / 2])
                else:                                    # oblouk: jedna strana dlouhého úzkého pásu
                    i = int(np.argmax(np.hypot(*(c - c[0]).T)))
                    j = int(np.argmax(np.hypot(*(c - c[i]).T)))
                    i, j = sorted((i, j))
                    q = np.asarray(LineString(c[i:j + 1] if j - i > 0 else c).simplify(.05).coords)
            cary.append((ID["znac"], FOTKY, q))
            n += 1
    print("značení", n)


def uzemi(cary):
    """Katastrální území, chráněná území, ulice."""
    J = dict(ku=[], chr=[], ulice=[])
    okno = shapely.box(X0, Z0, X1, Z1)
    G = []
    for q in kat("uzemi"):
        g = shapely.Polygon(xz(q["geometry"]["rings"][0]))
        g = g if g.is_valid else g.buffer(0)
        c = g.intersection(okno)
        if c.is_empty:
            continue
        G.append(g)
        for d in getattr(c, "geoms", [c]):
            if d.area > 2e4:
                m = shapely.maximum_inscribed_circle(d, tolerance=5)
                x, z = np.asarray(m.coords)[0]
                J["ku"].append([round(x), round(z), round(m.length), q["attributes"]["nazev"], int(q["attributes"]["kod"])])
    L = shapely.line_merge(shapely.union_all(shapely.boundary(np.array(G, object))))
    for l in getattr(L, "geoms", [L]):
        cary.append((ID["kuze"], MERENO, zjednodus(np.asarray(l.coords), .08)))
    DR = dict(npp="národní přírodní památka", npr="národní přírodní rezervace", pr="přírodní rezervace", pp="přírodní památka", evl="evropsky významná lokalita")
    for k, d in DR.items():
        for q in kat(k):
            for r in q["geometry"].get("rings", ()):
                p = xz(r)
                if not v_oblasti(p[:, 0], p[:, 1]).any():
                    continue
                cary.append((ID["chra"], MERENO, zjednodus(p, .3)))
            g = shapely.union_all([shapely.Polygon(xz(r)).buffer(0) for r in q["geometry"].get("rings", ())]).intersection(okno)
            if not g.is_empty:
                m = shapely.maximum_inscribed_circle(max(getattr(g, "geoms", [g]), key=lambda a: a.area), tolerance=5)
                x, z = np.asarray(m.coords)[0]
                J["chr"].append([round(x), round(z), round(m.length), q["attributes"]["nazev"], d, str(q["attributes"].get("cislo") or "")])
    for q in kat("ulice"):
        P = [xz(p) for p in q["geometry"].get("paths", ()) if len(p) > 1]
        g = shapely.line_merge(MultiLineString(P)).intersection(okno)
        for l in getattr(g, "geoms", [g]):
            if l.is_empty or l.geom_type != "LineString" or l.length < 8:
                continue
            p = zjednodus(np.asarray(l.coords), .1)
            cary.append((ID["ulos"], MERENO, p))
            J["ulice"].append([q["attributes"]["nazev"], np.round(p, 1).tolist()])
    print("k. ú.", len(J["ku"]), "chráněných", len(J["chr"]), "ulic", len(J["ulice"]))
    return J


def main():
    cary = []
    J = dict(vrs=vrstevnice(cary))
    D, G, U = parcely(cary)
    J["parcely"] = D
    technicka(cary)
    znaceni(cary)
    J.update(uzemi(cary))
    P, usek = lomene(cary)
    B = Balik(x0=X0, z0=Z0, krok=.1)
    for k, a in P.items():
        B.pole(k, a)
    B.uloz("vykres_mapa.bin")
    print("čar", len(P["n"]), "úseků", usek)
    N = collections.Counter(P["druh"].tolist())
    delka = collections.Counter()
    for d, _, p in cary:
        delka[d] += float(np.hypot(*np.diff(np.asarray(p, float), axis=0).T).sum())
    inv = {v: k for k, v in ID.items()}
    J["pocty"] = {inv[k]: [v, round(delka[k] / 1000, 1)] for k, v in N.items()}
    print(J["pocty"])
    with open(OUT + "vykres_mapa.json", "w", encoding="utf-8") as f:
        json.dump(J, f, ensure_ascii=False)


if __name__ == "__main__":
    sys.exit(main())
