"""Sonda 1 · auto: projede všechny vozovky a hledá, co na silnici nemá co dělat.

python3 auto.py [jen kontrola, …]; napřed `node test/provoz.mjs` (dráhy vozidel). Pravidla a zdroje jsou v docs/SONDY.md.
"""
import json
import pickle
import sys

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString

from zaklad import OUT, WEB, X0, Z0, Svet, Zprava, uhel

S = Svet()
Z = Zprava("auto")


def rovnomerne(c, krok):
    """Uzavřená nebo otevřená lomená čára po stejných krocích."""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    n = max(4, int(s[-1] / krok))
    u = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(u, s, c[:, 0]), np.interp(u, s, c[:, 1])], 1), s[-1] / n


def hrany():
    """Kraj vozovky: cikcak (střídavé výchylky od hladké čáry) a ostré zuby, které obrubník nemá."""
    V = shapely.union_all(S.druh("vozovka", "parkoviste"), grid_size=.01)
    zub = 0
    delka = 0.
    for r in shapely.get_rings(shapely.get_parts(V)):
        c = shapely.get_coordinates(r)
        L = shapely.length(r)
        if L < 6:
            continue
        delka += L
        q, k = rovnomerne(c, .25)
        q = q[:-1]
        n = len(q)
        w = int(3 / k) | 1                               # klouzavá přímka 3 m: výchylka středu
        if n < 4 * w:
            continue
        e = np.ones(w) / w
        p = np.vstack([q[-w:], q, q[:w]])
        m = np.stack([np.convolve(p[:, i], e, "same") for i in (0, 1)], 1)[w:-w]
        t = np.roll(m, -4, 0) - np.roll(m, 4, 0)
        t /= np.maximum(np.hypot(*t.T)[:, None], 1e-6)
        d = ((q - m) * np.stack([-t[:, 1], t[:, 0]], 1)).sum(1)
        # zub = výchylka přes 12 cm na obě strany v úseku 6 m aspoň třikrát po sobě
        z = np.where(np.abs(d) > .12, np.sign(d), 0)
        i = np.flatnonzero(z)
        if len(i) < 4:
            continue
        zm = i[1:][(z[i[1:]] != z[i[:-1]]) & (np.diff(i) * k < 2.2)]
        for a in zm[::1]:
            o = zm[(zm >= a) & (zm < a + 6 / k)]
            if len(o) >= 4 and (a == zm[0] or not ((zm < a) & (zm > a - 6 / k)).any()):
                j = o[len(o) // 2]
                Z.nalez("cikcak kraje vozovky", *q[j], np.abs(d[a:o[-1] + 1]).max(), "%d střídání na 6 m" % len(o), t[j])
                zub += 1
    Z.mira("cikcak kraje na 10 km", zub / delka * 1e4, "", "obrubník je rovný nebo v oblouku")


def ostruvky():
    """Drobné nezpevněné ostrůvky a klíny uvnitř vozovky; barva snímku řekne, jestli tam opravdu něco je."""
    V = shapely.get_parts(shapely.union_all(S.druh("vozovka", "parkoviste"), grid_size=.01))
    ost = 0
    for p in V:
        for r in shapely.get_interior_ring(p, np.arange(shapely.get_num_interior_rings(p))):
            g = shapely.polygons(r)
            a = shapely.area(g)
            if a > 60:
                continue
            c = shapely.point_on_surface(g)
            x, z = c.x, c.y
            v = 2 * a / max(shapely.length(r), 1e-6)     # střední šířka
            im = S.orto(x - 1, z - 1, x + 1, z + 1, "z")
            if not im.any():
                continue
            ref = S.orto(x - 6, z - 6, x + 6, z + 6, "z").reshape(-1, 3).astype(float)
            f = im.reshape(-1, 3).astype(float).mean(0)
            asf = np.percentile(ref.mean(1), 30)
            sed = np.ptp(f) / max(f.mean(), 1)
            ost += 1
            d = S.trida(x, z)
            if v < .25 and a > .3:
                Z.nalez("proužek uvnitř vozovky", x, z, a, "%s, šířka %.2f m" % (d, v))
            elif v >= .25 and d in ("trava", "les", "pole") and sed < .10 and abs(f.mean() - asf) < 14:     # dlážděný ostrůvek je šedý právem, zelený ne
                Z.nalez("ostrůvek bez opory ve snímku", x, z, a, "%s, šířka %.1f m, na snímku asfalt" % (d, v))
    Z.mira("ostrůvků do 60 m2 ve vozovce", ost)


def prekazky():
    """Stromy, sloupy a předměty uvnitř vozovky (víc než 0,3 m od kraje)."""
    V = S.druh("vozovka")
    t = STRtree(V)
    kr = shapely.boundary(V)

    def zkus(jm, P, mez):
        P = np.asarray(P, float)
        i, j = t.query(shapely.points(P), predicate="within")
        d = shapely.distance(shapely.points(P[i]), kr[j])
        for a, b in zip(i[d > mez], d[d > mez]):
            Z.nalez(jm + " ve vozovce", *P[a], b, "%.1f m od kraje" % b)
        Z.mira(jm + " ve vozovce", int((d > mez).sum()), " z %d" % len(P))
    zkus("strom", np.c_[S.stromy["x"], S.stromy["z"]], .3)
    o = S.objekty
    for k, mez in (("lampy", .3), ("skrine", .1), ("lavicky", .1), ("kose", .1), ("stozary", .3)):
        zkus(k, [(q[0], -q[1]) for q in o[k]], mez)


def drahy():
    """Kola všech vozidel musí stát na vozovce: pruhy i oblouky v křižovatkách z běžící simulace. Dvůr a účelová cesta smí být i zpevněná plocha."""
    with open(OUT + "sondy/drahy.json", encoding="utf-8") as f:
        D = json.load(f)
    voz = S.druh("vozovka", "parkoviste", "trat", "zeleznice")
    tv, tz = STRtree(voz), STRtree(np.concatenate([voz, S.druh("zpevnena", "stavba")]))
    cel, spat, k_ = 0, 0, 0
    for druh, L in (("pruh", D["pruhy"]), ("oblouk křižovatky", D["oblouky"])):
        for l in L:
            q = np.array(l["b_"])
            if len(q) < 2:
                continue
            c, _ = rovnomerne(q[:, :2], 1.)
            u = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]
            naz = np.abs(np.interp(np.linspace(0, u[-1], len(c)), u, q[:, 2]) - S.vyska(c[:, 0], c[:, 1])) < 1.6      # most a tunel mají vlastní vozovku
            t = np.gradient(c, axis=0)
            t /= np.maximum(np.hypot(*t.T)[:, None], 1e-6)
            n = np.stack([-t[:, 1], t[:, 0]], 1)
            st = tz if l.get("tr", 0) < 2 else tv
            vedle = np.zeros(len(c))
            for s in (-.8, .8):                          # kolo smí přesáhnout hranu o 25 cm: tak přesně je zaměřená i osa ulice
                b = shapely.points(c + n * s)
                i = st.query(b, predicate="dwithin", distance=.25)[0]
                vedle += naz & ~np.isin(np.arange(len(c)), i)
            cel += len(c)
            spat += int((vedle > 0).sum())
            k_ += int((vedle > 1).sum())
            i = np.flatnonzero(vedle > 0)
            if len(i) >= 3:
                m = i[len(i) // 2]
                Z.nalez("kola mimo vozovku (%s)" % druh, *c[m], len(i), "%d m, povrch %s" % (len(i), S.trida(*(c[m] + n[m] * .8))), t[m])
    Z.mira("jízdní dráhy s kolem mimo vozovku", 100 * spat / max(cel, 1), " %", "0")
    Z.mira("jízdní dráhy celým vozidlem mimo vozovku", 100 * k_ / max(cel, 1), " %", "0")
    for x, z, bus, w in D["stoji"]:
        Z.nalez("vozidlo uvázlo", x, z, w, "autobus" if bus else "auto")


def vysky():
    """Podélný a příčný sklon vozovky: schody a vlny po špatně srovnaném terénu."""
    skok = pric = n = 0
    for e in S.sit["edges"]:
        q = np.array([[a[0], -a[1], a[2]] for a in e[7]], float)
        if len(q) < 2 or e[2] == 0 and e[11] < 3:
            continue
        c, k = rovnomerne(q[:, :2], 1.)
        h = S.vyska(*c.T)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]
        y = np.interp(np.linspace(0, s[-1], len(c)), s, q[:, 2])
        if np.abs(h - y).max() > 1.6:                    # most nebo tunel: terén pod vozovkou neplatí
            continue
        n += len(c)
        if len(c) < 9:
            continue
        g = np.gradient(h, k)
        z = np.abs(g[4:] - g[:-4])
        i = int(np.argmax(z))
        if z[i] > .11:
            skok += 1
            Z.nalez("zlom výšky vozovky", *c[i + 2], z[i] * 100, "změna sklonu o %.0f %% na 4 m" % (z[i] * 100), c[min(i + 3, len(c) - 1)] - c[i])
        t = np.gradient(c, axis=0)
        t /= np.maximum(np.hypot(*t.T)[:, None], 1e-6)
        m = np.stack([-t[:, 1], t[:, 0]], 1)
        w = min(2.2, e[11] / 2 - .5)
        p = np.abs(S.vyska(*(c + m * w).T) - S.vyska(*(c - m * w).T)) / (2 * w)
        i = int(np.argmax(p))
        if p[i] > .10:
            pric += 1
            Z.nalez("příčný sklon vozovky", *c[i], p[i] * 100, "%.0f %%" % (p[i] * 100), t[i])
    Z.mira("zlomů výšky na 10 km", skok / max(n, 1) * 1e4)


def cary():
    """Podélné čáry: šířky podle TP 133, vlnění, směr podle ulice, řídká místa."""
    C = pickle.load(open(OUT + "cary.pkl", "rb"))
    U, J = [], []
    for i, e in enumerate(S.sit["edges"]):
        q = np.array([[a[0], -a[1]] for a in e[7]], float)
        U.append(np.stack([q[:-1], q[1:]], 1))
        J += [i] * (len(q) - 1)
    U = np.concatenate(U)
    J = np.array(J)
    t = STRtree(shapely.linestrings(U))
    D = U[:, 1] - U[:, 0]
    sir = {}
    vln = kriv = 0
    podel = {}
    for u, w, b, d in C:
        L = LineString(u).length
        sir[w] = sir.get(w, 0) + L
        if L > 6 and len(u) > 4:
            q, k = rovnomerne(u, 1.)
            a = np.unwrap(np.arctan2(*np.diff(q, axis=0).T[::-1]))
            z = np.sign(np.round(np.diff(a), 3))
            z = z[z != 0]
            zm = int((np.diff(z) != 0).sum())
            if zm > 3 + L / 12 and np.abs(np.diff(a)).max() > .02:
                vln += 1
                Z.nalez("zvlněná čára", *q[len(q) // 2], zm, "%d změn křivosti na %.0f m" % (zm, L))
        m = u.mean(0) if len(u) == 2 else np.array([np.interp(.5, np.linspace(0, 1, len(u)), u[:, i]) for i in (0, 1)])
        s = u[-1] - u[0]
        i = t.query_nearest(shapely.points(m), max_distance=9)
        if len(i) and L > 2.2:
            a = min(uhel(s, D[k]) for k in i)
            if 12 < a < 32 and d != "sraf":
                kriv += 1
                Z.nalez("čára šikmo k ulici", *m, a, "%.0f° k ose, délka %.1f m" % (a, L), s)
            if a < 12:
                podel.setdefault(int(J[i[0]]), []).append(L if isinstance(d, str) else L * 1.8)
    for w, L in sorted(sir.items()):
        Z.mira("čáry široké %.3f m" % w, L / 1000, " km")
    # ulice, kde má podle třídy a šířky být dělicí čára a není žádná
    bez = cel = 0.
    for i, e in enumerate(S.sit["edges"]):
        if e[2] < 3 or e[11] < 6:
            continue
        q = np.array([[a[0], -a[1]] for a in e[7]], float)
        L = np.hypot(*np.diff(q, axis=0).T).sum()
        cel += L
        if L > 25 and sum(podel.get(i, [])) < .35 * L:
            bez += L
            Z.nalez("ulice bez podélné čáry", *q[len(q) // 2], L, "%s, šířka %.1f m, třída %s" % (S.sit["names"][e[6]], e[11], e[2]), q[-1] - q[0])
    Z.mira("ulice třídy 3+ bez podélné čáry", 100 * bez / max(cel, 1), " %")


def auta():
    """Zaparkovaná auta: dvě v sobě a auto napříč tam, kde okolní stojí v řadě."""
    A = np.fromfile(WEB + "auta.bin", np.dtype([("x", "<i2"), ("n", "<i2"), ("a", "u1"), ("l", "u1"), ("w", "u1"), ("c", "u1", 3)]))
    c, a, l = np.c_[A["x"] / 10., -A["n"] / 10.], A["a"] / 255 * 2 * np.pi, A["l"][:, None] / 40.
    e, n = np.c_[np.cos(a), -np.sin(a)], np.c_[np.sin(a), np.cos(a)]
    P = shapely.polygons(np.stack([c + e * l * s + n * .9 * t for s, t in ((1, 1), (1, -1), (-1, -1), (-1, 1))], 1))
    i, j = STRtree(P).query(P, predicate="intersects")
    i, j = i[i < j], j[i < j]
    s = shapely.area(shapely.intersection(P[i], P[j])) / np.minimum(shapely.area(P[i]), shapely.area(P[j]))
    for k in np.flatnonzero(s > .12):
        Z.nalez("dvě zaparkovaná auta v sobě", *c[i[k]], s[k], "%.0f %% menšího vozu" % (100 * s[k]))
    Z.mira("zaparkovaných aut", len(A))


def hrboly():
    """Kraj vozovky výš nebo níž, než kam ukazuje její vnitřek: obrubník se pak vlní, u zdí a zahrad i o metr."""
    import cv2
    import ulice_vyska as U
    H = S.H.astype(float)
    M = U.maska("vozovka", "parkoviste")
    with open(OUT + "uzly/reseni.pkl", "rb") as f:
        R = pickle.load(f)
    for g in [z["g"] for z in R["zaplaty"]] + [m["mostovka"] for m in R["mosty"]]:       # rampy, schody a mosty mají vlastní výšky
        for p in shapely.get_parts(g.buffer(3)):
            cv2.fillPoly(M, [np.round(np.asarray(p.exterior.coords) - (X0 + .5, Z0 + .5)).astype(np.int32)], 0)
    d = np.where(M > 0, np.abs(U.okraje(H, np.full(H.shape, 9.)) - H), 0)
    n, L, st, ce = cv2.connectedComponentsWithStats((d > .25).astype(np.uint8))
    for i in range(1, n):
        if st[i, 4] >= 6:
            v = float(d[L == i].max())
            Z.nalez("kraj vozovky v jiné výšce", X0 + ce[i][0] + .5, Z0 + ce[i][1] + .5, v * st[i, 4], "%d m2, až %.1f m" % (st[i, 4], v))
    Z.mira("kraj vozovky mimo rovinu o víc než 0,25 m", 100 * (d > .25).sum() / M.sum(), "%", "0")


def main():
    vse = dict(auta=auta, hrany=hrany, ostruvky=ostruvky, prekazky=prekazky, drahy=drahy, vysky=vysky, hrboly=hrboly, cary=cary)
    for k in sys.argv[1:] or vse:
        vse[k]()
    Z.uloz(int(8))


if __name__ == "__main__":
    main()
