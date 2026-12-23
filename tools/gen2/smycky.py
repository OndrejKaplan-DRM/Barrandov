"""Odstavné koleje smyček Slivenec a Sídliště Barrandov podle zaměřených os: obě mají tři koleje, z mapy byla v modelu jen vnitřní.

Cesty se hledají v síti zaměřených os od konce příjezdové koleje po začátek odjezdové; na výhybce pokračuje kolej, která nemění směr.
"""
import numpy as np
import shapely
from shapely.ops import substring

SMYCKY = {"LS": ("B", "A"), "LB": ("D", "C")}             # smyčka: (příjezd, odjezd)
DALSI = {k + str(j): SMYCKY[k] for k in SMYCKY for j in (2, 3)}
KOLEJE = ("A", "B", "LS", "LS2", "LS3", "LB", "LB2", "LB3")


def _smer(l, konec):
    """Jednotkový směr ven z daného konce osy (0 = začátek, 1 = konec) dovnitř osy."""
    c = shapely.get_coordinates(l)
    a, b = (c[0], np.asarray(l.interpolate(min(2.5, l.length)).coords[0])) if konec == 0 else (c[-1], np.asarray(l.interpolate(max(0, l.length - 2.5)).coords[0]))
    return (b - a) / max(np.linalg.norm(b - a), 1e-9)


def cesty(L, p0, p1, s0, mez=460.):
    """Všechny cesty po osách L z bodu p0 (směr jízdy s0) do bodu p1."""
    L = [l for l in L if l.length > .3]
    blizko = [i for i, l in enumerate(L) if l.distance(shapely.Point(p0)) < 1.2]
    cil = [i for i, l in enumerate(L) if l.distance(shapely.Point(p1)) < 1.2]
    out = []
    for i in blizko:
        q = L[i].project(shapely.Point(p0))
        t = np.subtract(L[i].interpolate(min(q + 1, L[i].length)).coords[0], L[i].interpolate(max(q - 1, 0)).coords[0])
        kon = 1 if t @ s0 > 0 else 0
        usek = substring(L[i], q, L[i].length if kon else 0)
        zas = [(i, kon, [shapely.get_coordinates(usek)], usek.length, {i})]
        while zas:
            j, k, C, d, byl = zas.pop()
            if d > mez:
                continue
            bod = shapely.get_coordinates(L[j])[-1 if k else 0]
            ven = -_smer(L[j], k)                         # směr, kterým z osy vyjíždím
            for m, l in enumerate(L):
                if m in byl:
                    continue
                c = shapely.get_coordinates(l)
                for e, pt in ((0, c[0]), (1, c[-1])):
                    if np.hypot(*(pt - bod)) > .6 or _smer(l, e) @ ven < .93:
                        continue
                    if m in cil:
                        r = l.project(shapely.Point(p1))
                        u = substring(l, 0 if e == 0 else l.length, r)
                        out.append(np.concatenate([*C, shapely.get_coordinates(u)]))
                    else:
                        zas.append((m, 1 - e, C + [c if e == 0 else c[::-1]], d + l.length, byl | {m}))
    return out


def doplnit(T, L):
    """Přidá do T["paths"] zbylé koleje obou smyček (LS2, LS3, LB2, LB3), seřazené od vnitřní ven."""
    from scipy.ndimage import gaussian_filter1d
    for k in SMYCKY:
        o = T["paths"][k]
        P = np.c_[np.array(o["x"], float), -np.array(o["n"], float)]
        U = []
        for c in cesty(L, P[0], P[-1], P[min(4, len(P) - 1)] - P[0]):
            l = shapely.LineString(c)
            s = np.linspace(0, l.length, int(l.length / 2) + 1)
            q = np.array([l.interpolate(v).coords[0] for v in s])
            q = np.c_[gaussian_filter1d(q[:, 0], 1., mode="nearest"), gaussian_filter1d(q[:, 1], 1., mode="nearest")]
            U.append((float(np.mean(shapely.distance(shapely.points(q), shapely.LineString(P)))), q))
        U.sort(key=lambda u: u[0])
        print("smyčka", k, "kolejí", len(U), "střední odstup od vnitřní", [round(u[0], 1) for u in U])
        for j, (d, q) in enumerate(U[1:3], 2):
            y = np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(o["y"])), o["y"])
            T["paths"][k + str(j)] = dict(x=q[:, 0].round(3).tolist(), n=(-q[:, 1]).round(3).tolist(), y=y.round(3).tolist(), t="." * len(q), stops=[], names=[])


# Stožáry kolem smyček: Slivenec odečtený ze snímku 5 cm (technická mapa zná jen dva), Sídliště Barrandov z technické mapy.
# (prostřední stožár, stožáry s lanem k prostřednímu, stožáry s výložníkem k nejbližší koleji)
STOZARY = {
    "LS": ((-1871.2, 1101.2), ((-1916.5, 1089.4), (-1919.5, 1101.7), (-1917.6, 1114.3), (-1911.7, 1127.7), (-1901.3, 1139.), (-1887.8, 1146.5), (-1873.4, 1148.3), (-1857.8, 1147.2), (-1844.2, 1141.1),
                               (-1833., 1130.9), (-1827.1, 1120.), (-1824.1, 1106.)), ((-1905.8, 1070.7),)),
    "LB": ((-760.8, 153.3), ((-737.5, 130.4), (-748.5, 121.3), (-762.5, 118.9), (-776.2, 122.6), (-787.2, 131.3), (-793.8, 143.8), (-794.9, 157.9), (-790.1, 171.3), (-780.4, 181.6), (-768.8, 187.1)),
           ((-720.1, 173.5), (-725.3, 166.6), (-730.8, 149.3), (-762.1, 169.8))),
}


def zavesy(G, T, vyska=7.6, drat=5.6):
    """Stožáry smyček s lany do středu a věšáky nad každou kolejí; vrací body, kde drží trolejový drát (pro trolejove_vedeni)."""
    O, stoz = [], []
    for k, (stred, okraj, vyloz) in STOZARY.items():
        kol = [T.o[q] for q in KOLEJE if q.startswith(k)]
        L = [shapely.LineString(o["P"]) for o in kol]
        P, Y = np.concatenate([o["P"] for o in kol]), np.concatenate([o["y"] for o in kol])

        def zem(p):
            return float(Y[np.argmin(np.hypot(*(P - p).T))])
        c = np.array(stred)
        for p in (stred, *okraj, *vyloz):
            y = zem(p)
            stoz.append(p)
            G.b((92, 97, 101), "kov").trubka([[p[0], y - .5, p[1]], [p[0], y + vyska * .5, p[1]], [p[0], y + vyska, p[1]]], .11, 9)
            G.b((150, 147, 140), "beton").kvadr([p[0], y - .45, p[1]], np.array([1., 0.]), .6, .6, .6)
        G.b((52, 50, 48), "drat")
        for p in okraj:
            a, b = np.array([p[0], zem(p) + vyska - .35, p[1]]), np.array([c[0], zem(c) + vyska - .35, c[1]])
            f = np.linspace(0, 1, 13)[:, None]
            lano = a + (b - a) * f - np.array([0, 1.1, 0]) * (4 * f * (1 - f))
            G.trubka(lano, .008, 4)
            for l in L:
                for g in shapely.get_parts(shapely.intersection(l, shapely.LineString([p, stred]))):
                    q = np.asarray(g.coords[0])
                    if O and min(np.hypot(*(q - o)) for o in O) < .5:
                        continue
                    t = np.hypot(*(q - a[[0, 2]])) / max(np.hypot(*(b - a)[[0, 2]]), 1e-6)
                    G.trubka([[q[0], zem(q) + drat, q[1]], [q[0], a[1] + (b[1] - a[1]) * t - 1.1 * 4 * t * (1 - t), q[1]]], .006, 3)
                    O.append(q)
        G.b((96, 100, 104), "kov")
        for p in vyloz:
            q = min((np.asarray(l.interpolate(l.project(shapely.Point(p))).coords[0]) for l in L), key=lambda r: np.hypot(*(r - p)))
            y = zem(p)
            G.trubka([[p[0], y + 6.7, p[1]], [q[0], y + 6.15, q[1]]], .03, 6)
            G.trubka([[p[0], y + vyska - .1, p[1]], [(p[0] + 2 * q[0]) / 3, y + 6.35, (p[1] + 2 * q[1]) / 3]], .012, 4)
            O.append(q)
    return O, stoz
