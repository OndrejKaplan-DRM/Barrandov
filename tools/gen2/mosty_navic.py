"""Mosty a lávky, které 3D model města nemá: osa z OpenStreetMap, šířka z obrysů technické mapy (71425), výška z terénu na koncích.

Model města je z roku 2009 a drobné mosty vynechává (44 ze 48 + 44; sonda dron, prosinec 2026). Staví se jen tam, kde je pod osou opravdu volno;
propustky, u kterých výškopis žádnou prohlubeň nemá, zůstanou součástí terénu.
Výstup mosty_navic.pkl má stejný tvar jako mosty3d.pkl: [(pořadí, vlastnosti, body (n, 3), začátky smyček)], lávky ID 12xxxxx, ostatní 13xxxxx.
"""
import os
import sys

import numpy as np
import shapely
from shapely.geometry import LineString

from spolecne import X0, X1, Z0, Z1, uloz

sys.path[:0] = ["/home/claude/barrandov/gen", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly")]
from zdroje import Zdroje, uroven  # noqa: E402

SIRKA = dict(rail=4.6, footway=2.6, path=1.7, cycleway=3., steps=2., pedestrian=3., track=3.2, service=4.5, living_street=5., residential=6., unclassified=6., tertiary=7.5, secondary=8.)
PESI = ("footway", "path", "cycleway", "steps", "pedestrian")
VYNECH = {1104786362, 31928696, 79854768, 79854791}          # rampa u Barrandovského mostu má model; lávka u Malé Chuchle je níž jako celek
# profil mostovky ručně: cesta → [(vzdálenost od začátku osy, výška)], tam, kde nad ní rostou stromy nebo je lomená
PROFIL = {111767331: [(0, 25.1), (5.6, 25.6), (10.5, 26.3), (33.5, 26.3)], 905612856: [(0, 24.7), (33, 26.3)]}
RUCNE = [dict(id=79854768, osa=[(962.2, -1328.4), (979.6, -1330.9)], w=2.2, druh="steps")]    # tři navazující kusy jedné lávky


def konec(Z, p, d):
    """Výška cesty těsně za koncem mostu."""
    n = np.array([-d[1], d[0]])
    o = np.repeat([.8, 1.6, 2.6], 3)
    h = Z.vyska(*np.array([p + d * a + n * w for a, w in zip(o, [-.5, 0, .5] * 3)]).T)
    k, y0 = np.polyfit(o, h, 1)                          # ve svahu by průměr byl o půl metru výš, než je cesta u mostu
    return float(np.median(h - k * o) + k * .3) if abs(k) < .6 else float(np.median(h))


def obrys(Z, l, w):
    """Příčný rozsah a délka mostovky podle čar 71425 rovnoběžných s osou; (v0, v1, u0, u1), nebo výchozí šířka."""
    c = shapely.get_coordinates(l)
    e = (c[-1] - c[0]) / max(np.hypot(*(c[-1] - c[0])), 1e-9)
    n = np.array([-e[1], e[0]])
    C = [q for q in Z.linie.get(71425, ()) if q.intersects(l.buffer(w / 2 + 2.5, cap_style="flat"))]
    v = []
    for q in C:
        r = shapely.get_coordinates(q) - c[0]
        u, y = r @ e, r @ n
        for i in range(len(r) - 1):
            d = np.hypot(u[i + 1] - u[i], y[i + 1] - y[i])
            k = np.clip(np.sort(u[i:i + 2]), -1.2, l.length + 1.2)
            if d > .6 and abs(u[i + 1] - u[i]) > .985 * d and max(abs(y[i]), abs(y[i + 1])) < w / 2 + 2.5 and k[1] > k[0]:
                v.append(((y[i] + y[i + 1]) / 2, *k))
    if v:
        v = np.array(v)
        dl = v[:, 2] - v[:, 1]
        dost = [dl[np.abs(v[:, 0] - y) < .4].sum() > .35 * l.length for y in v[:, 0]]     # okraj je vidět aspoň na třetině délky
        v = v[dost]
        if len(v) and v[:, 0].min() < -.3 and v[:, 0].max() > .3:
            return float(v[:, 0].min()), float(v[:, 0].max()), float(min(v[:, 1].min(), 2.5)), float(max(v[:, 2].max(), l.length - 2.5))
    return -w / 2, w / 2, -.3, l.length + .3


def deska(c, e, n, v0, v1, U, Y, t):
    """Mostovka po úsecích: vršek, spodek, boky a čela jako mnohoúhelníky."""
    b = lambda u, v, y: np.array([*(c + e * u + n * v), y])[[0, 2, 1]]
    F = []
    for i in range(len(U) - 1):
        (a, y0), (d, y1) = (U[i], Y[i]), (U[i + 1], Y[i + 1])
        F.append([b(a, v0, y0), b(a, v1, y0), b(d, v1, y1), b(d, v0, y1)])
    for i in range(len(U) - 1):
        (a, y0), (d, y1) = (U[i], Y[i]), (U[i + 1], Y[i + 1])
        F.append([b(a, v0, y0 - t), b(a, v1, y0 - t), b(d, v1, y1 - t), b(d, v0, y1 - t)])
        for v in (v0, v1):
            F.append([b(a, v, y0), b(d, v, y1), b(d, v, y1 - t), b(a, v, y0 - t)])
    for u, y in ((U[0], Y[0]), (U[-1], Y[-1])):
        F.append([b(u, v0, y), b(u, v1, y), b(u, v1, y - t), b(u, v0, y - t)])
    return [np.array(f + f[:1]) for f in F]


def main():
    Z = Zdroje()
    M = shapely.union_all([m["obrys"] for k, m in Z.mosty.items() if k < 1200000]).buffer(1.)
    out, popis = [], []
    ways = [(l, t) for l, t in zip(Z.osm["cesty"], Z.osm["c_vl"]) if t.get("bridge") not in (None, "no") and t["id"] not in VYNECH]
    ways += [(LineString(r["osa"]), dict(id=r["id"], highway=r["druh"], width=r["w"])) for r in RUCNE]
    for l, t in ways:
        druh = "rail" if t.get("railway") in ("rail", "light_rail") else t.get("highway")
        c = shapely.get_coordinates(l)
        if druh is None or c[:, 0].min() < X0 + 6 or c[:, 0].max() > X1 - 6 or c[:, 1].min() < Z0 + 6 or c[:, 1].max() > Z1 - 6 or l.length < 4:
            continue
        if shapely.intersection(l, M).length > .5 * l.length or uroven(t) < 0:
            continue
        L = float(np.hypot(*(c[-1] - c[0])))
        e = (c[-1] - c[0]) / max(L, 1e-9)
        n = np.array([-e[1], e[0]])
        try:
            w = float(str(t.get("width")).replace("m", ""))
        except ValueError:
            w = SIRKA.get(druh, 6.)
        v0, v1, u0, u1 = obrys(Z, LineString([c[0], c[-1]]), w)
        if t["id"] in PROFIL:
            p = PROFIL[t["id"]]
            U = [u for u, _ in p]
            Y = [y for _, y in p]
        else:
            U = [u0, u1]
            Y = [konec(Z, c[0] + e * u0, -e), konec(Z, c[0] + e * u1, e)]
        s = np.linspace(U[0] + .5, U[-1] - .5, 40)
        q = c[0] + e * s[:, None]
        volno = np.interp(s, U, Y) - Z.vyska(*q.T)
        if volno.max() < (.45 if druh in PESI else .9) or abs(Y[-1] - Y[0]) > .25 * (U[-1] - U[0]) + .3:
            popis.append((t["id"], druh, round(L), "bez volna %.1f" % volno.max()))
            continue
        if druh == "rail":
            Y = [y + .02 for y in Y]
        k = (1200000 if druh in PESI else 1300000) + len(out)
        tl = float(np.clip(L / 28, .22, .5)) if druh in PESI else float(np.clip(L / 20, .5, 1.1))
        out.append((k, deska(c[0], e, n, v0, v1, U, Y, tl), druh))
        popis.append((t["id"], druh, "%.0f × %.1f m" % (U[-1] - U[0], v1 - v0), "volno %.1f" % volno.max(), tuple(np.round((c[0] + c[-1]) / 2).astype(int).tolist()), k))
    J = [(i, dict(ID_BUD=k, TYP="Most", DRUH=d), f, [0]) for k, F, d in out for i, f in enumerate(F)]
    uloz("mosty_navic.pkl", J)
    print("mostů navíc", len(out))
    for p in popis:
        print("  ", *p)


if __name__ == "__main__":
    main()
