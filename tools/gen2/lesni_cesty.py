"""Cesty v lese a mezi poli: jeden pás po skutečné ose, hlína a štěrk místo asfaltu.

Technická mapa vede polní a lesní cesty jako parcelu vozovky: široký pás asfaltu, často rozdělený na dvě půlky a o pár metrů vedle cesty,
kterou je vidět na snímku. Pěšina z OSM se pak kreslila podél něj podruhé. Kde podél parcely vede cesta z OSM, rozhoduje ona (osa na snímku sedí):
- nezpevněná cesta (i lesní a polní cesta, u které mapa povrch neuvádí): parcela se změní v zeleň, po ose leží štěrk nebo hlína obvyklé šířky;
- zpevněná cesta: totéž jen tam, kde je parcela širší než 3,9 m; užší pás je změřená vozovka a zůstává.
Parcela, podél které žádná cesta z mapy nevede, zůstává také. Ulic, po kterých jezdí auta, dvorů, širokých ploch a okolí domů se to netýká.

python3 lesni_cesty.py → lesni_cesty.pkl [(druh, kód, plocha)] v pořadí kladení; pridej(S) je položí na mozaiku.
"""
import os
import sys

import numpy as np
import shapely
from shapely import LineString, STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
from spolecne import OUT, uloz, vystup  # noqa: E402

HLINA = ("dirt", "ground", "grass", "earth", "mud", "sand", "unpaved", "woodchips")
STERK = ("gravel", "fine_gravel", "compacted", "pebblestone", "rock")
DLAZBA = ("paving_stones", "sett", "concrete", "concrete:plates", "concrete:slabs", "cobblestone", "wood", "paved", "plastic")
DRUHY = ("track", "path", "footway", "cycleway", "service", "bridleway", "pedestrian")
SIRE = dict(track=2.8, service=3.2, cycleway=2.6, bridleway=1.6, footway=2., path=1.4, pedestrian=3.)
MLAT, PESINA = 798, 799
OD_DOMU, SIROKE, VYCHOD, ZMERENA, VEDLE = 30., 9., 1240., 3.9, 7.


def cesty():
    """[(značky, osa)] všech cest z mapy bez ulic."""
    import geo
    N, W, _ = geo.osm()
    return [(t, LineString(geo.pts(N, W[i])[:, :2] * (1, -1))) for i, (u, t) in W.items()
            if t.get("highway") in DRUHY and len(u) > 1 and t.get("tunnel") != "yes" and t.get("bridge") != "yes"]


def povrch(t):
    """(druh, kód) povrchu cesty podle mapy."""
    s, g, h = t.get("surface"), t.get("tracktype"), t["highway"]
    if s in STERK or s is None and g == "grade2":
        return "chodnik", MLAT
    if s in HLINA or s is None and g in ("grade3", "grade4", "grade5"):
        return "chodnik", PESINA
    if s in DLAZBA:
        return "chodnik", 702
    if s == "asphalt" or g == "grade1" or h in ("service", "cycleway", "pedestrian") or t.get("lit") == "yes":
        return "vozovka", 701
    return "chodnik", PESINA if h == "path" else MLAT


def zelen(p, t, S):
    """Druh a kód zeleně, která plochu nejvíc obklopuje."""
    c = {}
    b = p.buffer(1.)
    for i in t.query(b, predicate="intersects"):
        if S[i][0] in ("les", "trava", "pole"):
            c[S[i][:2]] = c.get(S[i][:2], 0) + shapely.intersection(S[i][2], b).area
    return max(c, key=c.get) if c else ("trava", 400)


def spocti(S):
    import jizdni
    import stanice_tvary
    from koleje import tvary
    E, _ = jizdni.hrany(vse=True)
    ulice = STRtree([LineString([(p[0], -p[1]) for p in e[7]]) for e in E if len(e[7]) > 1])
    domy = shapely.union_all([s[2] for s in S if s[0] == "dum" and s[2].area > 45]).buffer(OD_DOMU)
    shapely.prepare(domy)
    rampa = shapely.Point(tvary().xz([stanice_tvary.RAMPA["bod"]])[0])       # mapa ji vede jako vozovku, ale není to polní cesta
    U = shapely.union_all([p for d, k, p in S if d == "vozovka" and k not in (797, MLAT, PESINA) and p.area > 12 and p.bounds[0] < VYCHOD and not p.contains(rampa)
                           and not len(ulice.query(p, predicate="dwithin", distance=1.5)) and not domy.contains(p)], grid_size=.01)
    F = shapely.difference(shapely.difference(U, domy), U.buffer(-SIROKE / 2).buffer(SIROKE / 2 + .6))
    F = [p for p in shapely.get_parts(F) if p.area > 6]
    C = cesty()
    T = STRtree([l for _, l in C])
    t = STRtree(np.array([s[2] for s in S], object))
    zel, pas, n = {}, {}, [0, 0., 0, 0.]
    for p in F:
        b = p.buffer(4.)
        q = T.query(b, predicate="intersects")
        R = sorted(((l, j, g) for j in q for g in shapely.get_parts(shapely.intersection(C[j][1], b)) if g.geom_type == "LineString" and (l := g.length) > 16), key=lambda a: -a[0])
        for l, j, g in R:                                # kratší kus cestu jen kříží
            r = shapely.intersection(p, g.buffer(6., cap_style="flat"))
            if r.is_empty or r.area < 1.2 * l:
                continue
            d = povrch(C[j][0])
            # druhý pás téže cesty: krajnice nebo pěšina, kterou vedle ní mapa nakreslila podruhé a žádná jiná cesta po ní nevede
            o = shapely.difference(g.buffer(VEDLE, cap_style="flat"), shapely.union_all([p.buffer(.02), *(
                shapely.intersection(C[m][1], g.buffer(VEDLE + 2)).buffer(SIRE[C[m][0]["highway"]] / 2 + .6) for m in T.query(g, predicate="dwithin", distance=VEDLE) if m != j)]))
            o = [shapely.intersection(o, S[i][2]) for i in t.query(o, predicate="intersects") if S[i][0] == "chodnik" and S[i][1] in (702, MLAT, PESINA)]
            if o and (a := shapely.union_all(o)).area > 2:
                zel.setdefault(zelen(r, t, S), []).append(a)
                n[2], n[3] = n[2] + 1, n[3] + a.area
            if d[1] not in (MLAT, PESINA) and r.area / l < ZMERENA:
                p = shapely.difference(p, r)             # změřená vozovka zůstává
                continue
            zel.setdefault(zelen(r, t, S), []).append(r)
            pas.setdefault(d, []).append(g.buffer(SIRE[C[j][0]["highway"]] / 2))
            p = shapely.difference(p, r)
            n[0], n[1] = n[0] + 1, n[1] + r.area
    out = [(*z, shapely.union_all(g)) for z, g in zel.items()]
    # povrchy od nejhoršího k nejlepšímu: zpevněná cesta překryje pěšinu, ne naopak
    out += [(*d, shapely.union_all(pas[d])) for d in sorted(pas, key=lambda k: -k[1])]
    print("lesních a polních cest", n[0], "parcel na zeleň %.0f m2," % n[1], "zdvojených pěšin %d (%.0f m2)" % (n[2], n[3]), {d: round(shapely.union_all(g).area) for d, g in pas.items()})
    return out


def pridej(S):
    """Plochy z lesni_cesty.pkl; přepisují jen zeleň, pěšiny a asfalt parcel, domy a ostatní zpevněné plochy zůstávají."""
    from rucne_plochy import poloz
    if not os.path.exists(OUT + "lesni_cesty.pkl"):
        return S
    Q = vystup("lesni_cesty.pkl")
    parcely = shapely.union_all([g for d, _, g in Q if d in ("les", "trava", "pole")]).buffer(.02)
    for druh, kod, g in Q:
        if druh in ("vozovka", "chodnik"):
            t = STRtree(np.array([s[2] for s in S], object))
            ok = [S[i][2] for i in t.query(g, predicate="intersects") if S[i][0] in ("les", "trava", "pole") or S[i][0] == "chodnik" and S[i][1] in (702, MLAT, PESINA)]
            g = shapely.intersection(g, shapely.union_all([*ok, parcely]))
        S = poloz(S, druh, kod, g)
    return S


def main():
    from zdroje import Zdroje
    uloz("lesni_cesty.pkl", [])
    uloz("lesni_cesty.pkl", spocti(Zdroje().plochy[0]))


if __name__ == "__main__":
    sys.exit(main())
