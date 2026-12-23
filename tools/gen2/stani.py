"""Čáry parkovacích stání tam, kde auta stojí v řadě vedle sebe (doplní znaceni.pkl).

Z letecké fotky je vidět jen zlomek čar, protože je zakrývají auta. Poloha aut ale říká, jak je řada rozměřená:
hledá se společný směr, rozteč 2,3 až 2,8 m a posun; čáry se kreslí i do volných míst uprostřed řady. Každá čára se pak hledá na snímku:
viditelná se posune na své místo, na holé zemi se nekreslí a zakryté se kreslí jen v řadě, kde je víc čar vidět než chybí.
"""
import json

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import Polygon

import namesti
import nater
import overeni
from spolecne import OUT, uloz, vystup

DELKA, SIRKA = 4.8, .12
OBJEKTY = "/home/claude/barrandov/web/data/objekty.json"     # lampy z předchozího běhu


def auta():
    A = np.fromfile(OUT + "auta0.bin", np.dtype([("x", "<i2"), ("n", "<i2"), ("a", "u1"), ("l", "u1"), ("w", "u1"), ("c", "u1", 3)]))
    a = A["a"] / 255 * 2 * np.pi
    return np.c_[A["x"] / 10., -A["n"] / 10.], np.c_[np.cos(a), -np.sin(a)]


def rady(p, d):
    """Skupiny aut stojících vedle sebe: indexy."""
    t = STRtree(shapely.points(p))
    i, j = t.query(shapely.points(p), predicate="dwithin", distance=8.3)
    m = i < j
    i, j = i[m], j[m]
    v = p[j] - p[i]
    n = np.c_[-d[:, 1], d[:, 0]]
    ok = (np.abs((d[i] * d[j]).sum(1)) > .985) & (np.abs((v * d[i]).sum(1)) < 1.1) & (np.abs((v * n[i]).sum(1)) > 1.9)
    otec = list(range(len(p)))

    def kor(a):
        while otec[a] != a:
            otec[a] = otec[otec[a]]
            a = otec[a]
        return a
    for a, b in zip(i[ok], j[ok]):
        otec[kor(a)] = kor(b)
    S = {}
    for a in range(len(p)):
        S.setdefault(kor(a), []).append(a)
    return [np.array(s) for s in S.values() if len(s) >= 3]


def rozmer(u):
    """Rozteč a posun stání z příčných poloh aut: (rozteč, posun, průměrná odchylka v metrech)."""
    nej = None
    for s in np.arange(2.3, 2.81, .02):
        f = np.angle(np.exp(2j * np.pi * u / s).mean()) / 2 / np.pi * s
        r = np.abs((u - f + s / 2) % s - s / 2)
        k = np.round((u - f) / s)
        if len(np.unique(k)) < len(u):                   # dvě auta v jednom stání: rozteč je moc velká
            continue
        c = r.mean() + .25 * abs(s - 2.5)
        if nej is None or c < nej[0]:
            nej = (c, s, f, r.mean())
    return nej and nej[1:]


def useky(u):
    """Řada rozdělená tam, kde se rozměření mění (sloup, vjezd, jiná šíře stání): [(indexy, rozteč, posun)]."""
    m = rozmer(u) if len(u) > 1 else None
    if m and np.abs((u - m[1] + m[0] / 2) % m[0] - m[0] / 2).max() < .55 and m[2] < .32:
        return [(np.arange(len(u)), *m[:2])]
    if len(u) < 4:
        return []
    o = np.argsort(u)
    nej = None
    for k in range(2, len(u) - 1):                       # dělit v mezeře, po které obě části sedí nejlépe
        A = [rozmer(u[q]) for q in (o[:k], o[k:])]
        c = sum((q[2] if q else .6) * n for q, n in zip(A, (k, len(u) - k))) - .02 * (u[o[k]] - u[o[k - 1]])
        if nej is None or c < nej[0]:
            nej = (c, k)
    return [(q[i], s, f) for q in (o[:nej[1]], o[nej[1]:]) for i, s, f in useky(u[q])]


def main():
    p, d = auta()
    S = vystup("plochy.pkl")
    Z = [z for z in vystup("znaceni.pkl") if len(z) < 3 or z[2] not in ("stani", "rastr")]
    Z = overeni.modre(Z, shapely.union_all([s[2] for s in S if s[0] == "vozovka"]))
    Z = nater.cista(Z, np.array([(q[0], -q[1]) for q in json.load(open(OBJEKTY))["lampy"]], float))
    pk = np.array([s[2] for s in S if s[0] in ("parkoviste", "vozovka")], object)
    jen_p = np.array([s[2] for s in S if s[0] == "parkoviste"], object)
    na = np.zeros(len(p), bool)
    na[STRtree(jen_p).query(shapely.points(p), predicate="within")[0]] = True
    kde = np.flatnonzero(na)
    p, d = p[na], d[na]
    posun = {}                                           # auto: (nová poloha, směr): blíž středu stání, ale ne úplně rovně
    t, tz = STRtree(pk), STRtree(np.array([z[1] for z in Z], object))
    out, rad, pryc = [], 0, 0
    pocet = dict(vidim=0, neni=0, zakryto=0, foto=0)
    for r in rady(p, d):
        s2 = d[r] * np.sign(d[r] @ d[r[0]])[:, None]
        e = s2.mean(0)
        e /= np.linalg.norm(e)
        n = np.array([-e[1], e[0]])
        c = p[r].mean(0)
        u, v = (p[r] - c) @ n, (p[r] - c) @ e
        sklon, pos = np.polyfit(u, v, 1) if np.ptp(u) > 6 else (0., float(np.median(v)))
        sklon = float(np.clip(sklon, -.5, .5))
        U = useky(u)
        pryc += not U
        cary, srovnat, stav = [], {}, dict.fromkeys(pocet, 0)
        for w, s, f in U:
            k = np.round((u[w] - f) / s)
            for q in np.arange(k.min(), k.max() + 2) - .5:
                uu = f + q * s
                if np.abs(u - uu).min() < .75:
                    continue                             # čára by vedla pod autem
                a = c + n * uu + e * (sklon * uu + pos)
                g = Polygon([a + e * x + n * y for x, y in ((-DELKA / 2, -SIRKA / 2), (DELKA / 2, -SIRKA / 2), (DELKA / 2, SIRKA / 2), (-DELKA / 2, SIRKA / 2))])
                x = shapely.intersection(shapely.union_all(pk[t.query(g, predicate="intersects")]), g)
                x = [y for y in shapely.get_parts(x) if y.geom_type == "Polygon" and y.area > .15]
                if not x or sum(y.area for y in x) < .55 * g.area:
                    continue
                if len(tz.query(shapely.LineString([a - e * 1.2, a + e * 1.2]).buffer(.45, cap_style="flat"), predicate="intersects")):
                    stav["foto"] += 1
                    continue                             # tady už je čára z fotky
                j, o, w_ = nater.dukaz(a, e, DELKA)
                stav[j] += 1
                if j == "vidim":                         # přesná poloha a směr podle snímku
                    e2 = e * np.cos(w_) + n * np.sin(w_)
                    x = [shapely.transform(y, lambda q, b=np.c_[e2, [-e2[1], e2[0]]], o=o: a + np.c_[(q - a) @ e, (q - a) @ n + o] @ b.T) for y in x]
                if j != "neni":
                    cary.append((j, x))
            zb = u[w] - (f + k * s)
            nz = np.clip(zb * .45, -.24, .24)
            for i, a, b in zip(r[w], nz - zb, d[r[w]]):
                e2 = e if b @ e > 0 else -e
                q = b * .35 + e2 * .65
                srovnat[int(kde[i])] = ((p[i] + n * a).tolist(), (q / np.linalg.norm(q)).tolist())
        for j in pocet:
            pocet[j] += stav[j]
        jiste = stav["vidim"] + stav["foto"] >= stav["neni"]
        cary = [y for j, x in cary if j == "vidim" or jiste for y in x]
        out += [("bila", y) for y in cary]
        if cary:
            posun.update(srovnat)
        rad += bool(cary)
    print("řad", rad, "bez pravidelné rozteče", pryc, "čar stání", len(out), "poloh", pocet)
    uloz("znaceni.pkl", Z + [(b, y, "stani") for b, y in out] + namesti.rastr(vystup("plochy.pkl")))
    uloz("stani.pkl", posun)
    print("aut srovnaných do stání", len(posun))


if __name__ == "__main__":
    main()
