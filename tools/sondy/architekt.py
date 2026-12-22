"""Sonda 5 · architekt: sedí na sebe počty bytů, podlaží, vchodů, lodžií a výška domů? Kolik aut se nevejde na ulici?

python3 architekt.py. Dopočet uspořádání je v tools/gen2/domy_uvnitr.py, zdroje a pravidla v docs/ARCHITEKT.md.
"""
import collections
import json
import sys

import numpy as np
import shapely
from shapely import STRtree

from zaklad import HRANICE, OUT, WEB, X0, Z0, Z1, Svet, Zprava, vystup

from zastavba import pudorysy3d, ruian  # noqa: E402

S = Svet()
Z = Zprava("architekt")
U = json.load(open(WEB + "uvnitr.json", encoding="utf-8"))
I = {i[0]: i for i in S.json("budovy")["info"]}
D = {int(k): p for k, p in pudorysy3d().items() if X0 < p.centroid.x < HRANICE and Z0 < p.centroid.y < Z1}


def vyska():
    """Konstrukční výška podlaží: panelák 2,8 m, nový dům 2,9–3,3 m; přízemí a střecha přidají do 2 m."""
    v = []
    for b, p in D.items():
        d = U.get(str(b), {}).get("d", {})
        if b not in I or U.get(str(b), {}).get("t") != "Bytový dům" or not d.get("podlazi"):
            continue
        H, n = I[b][4] - I[b][3], d["podlazi"]
        v.append(H / n)
        if not 2.35 < H / n < 3.9 and p.area > 90:
            Z.nalez("výška domu nesedí s počtem podlaží", p.centroid.x, p.centroid.y, H / n, "%.1f m na %d podlaží (č. %d)" % (H, n, b))
    Z.mira("výška na podlaží, medián", float(np.median(v)), "m", "2,8 m panelák, 2,9–3,3 m nový dům")


def byty():
    s = [(b, u["o"]["soulad"], u) for b, u in U.items() if "byty" in u.get("o", {}) and int(b) in D]
    Z.mira("bytových domů s dopočteným patrem", len(s))
    Z.mira("soulad bytů, podlaží, vchodů a půdorysu, medián", float(np.median([q[1] for q in s])), "", "1 = vychází přesně")
    for b, k, u in s:
        if k < .6:
            c = D[int(b)].centroid
            Z.nalez("byty nevycházejí na patra", c.x, c.y, k, "%s bytů, %s podlaží, %d vchodů" % (u["d"].get("bytu"), u["d"].get("podlazi"), u["o"]["sekci"]))


def lodzie():
    """Skoro každý byt na Barrandově má lodžii nebo balkon: v modelu jich má být aspoň tolik, kolik je velkých bytů."""
    L = np.asarray(vystup("budovy.pkl")["lodz"], float)
    t = STRtree(shapely.points(L[:, 0], L[:, 2]))
    G, A = ruian()
    n = f = 0
    for g, a in zip(G, A):
        k = a.get("pocetbytu") or 0
        c = g.centroid
        if k < 8 or not (X0 < c.x < HRANICE and Z0 < c.y < Z1):
            continue
        m = len(t.query(g.buffer(2.2), predicate="contains"))
        n += k
        f += min(m, k)
        if m < .45 * k:
            Z.nalez("málo lodžií na počet bytů", c.x, c.y, k - m, "%d lodžií na %d bytů, %s podlaží" % (m, k, a.get("pocetpodlazi")))
    Z.mira("bytů s lodžií nebo balkonem", 100 * f / max(n, 1), "%", "skutečnost odhadem 85–95 %")


def druhy():
    c = collections.Counter(U[str(b)]["t"] for b in D if str(b) in U)
    ob = sum(v for k, v in c.items() if k in ("Provozní stavba", "Vedlejší stavba", "Objekt k bydlení", "Budova"))
    Z.mira("domů zatříděných podle dokladů", 100 * (1 - ob / max(sum(c.values()), 1)), "%", "zbytek jen podle velikosti")
    print("  ", dict(c.most_common(16)))


def garaze():
    """Bilance aut: byty × 0,85 auta − auta na ulici = kolik jich stojí v garážích nebo je pryč (snímek je z dopoledne)."""
    G, A = ruian()
    d = np.fromfile(OUT + "auta0.bin", dtype=[("x", "<i2"), ("n", "<i2"), ("r", "u1", 6)])
    ta = STRtree(shapely.points(d["x"] / 10., -d["n"] / 10.))
    OBL = {"sídliště Barrandov": shapely.box(-560, -640, 620, 760), "Nový Barrandov (na západ od sídliště)": shapely.box(-1300, -640, -560, 760)}
    for jm, o in OBL.items():
        k = [(a.get("pocetbytu") or 0, 1970 + (a.get("dokonceni") or 0) / 1000 / 31556952) for g, a in zip(G, A) if o.contains(g.centroid)]
        b = sum(q[0] for q in k)
        nove = sum(q[0] for q in k if q[1] >= 1996)
        ulice = len(ta.query(o, predicate="contains"))
        Z.mira(jm + ": bytů", b)
        Z.mira(jm + ": aut na ulici a parkovištích", ulice, "", "%.2f na byt" % (ulice / max(b, 1)))
        Z.mira(jm + ": odhad stání v podzemních garážích", round(nove * .95), "", "domy po roce 1996, 0,95 stání na byt")


if __name__ == "__main__":
    for f in (vyska, byty, lodzie, druhy, garaze) if len(sys.argv) < 2 else [globals()[a] for a in sys.argv[1:]]:
        f()
    Z.uloz()
