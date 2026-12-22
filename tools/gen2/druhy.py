"""Co na každém dílku technické mapy opravdu je: ulice, parkoviště, chodník, tráva, zpevněný dvůr, hlína, pěšina.

Technická mapa má u ploch jen hrubý kód a stáří 1994–2024. Rozhodují důkazy: síť ulic a cest (OSM), auta na snímku, živá zeleň (NDVI),
jarní zeleň bez listí, barva a jas. Vstup plochy_tm.pkl, snimek_ploch.pkl; výstup plochy0.pkl [(třída, kód, polygon)] a druhy_zmeny.pkl.
Kódy navíc: 799 pěšina (hlína), 798 mlatová cesta, 797 hlína.
"""
import collections
import sys

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString

sys.path.insert(0, "/home/claude/barrandov/gen")
import geo  # noqa: E402

import skvrny  # noqa: E402
import zastavba  # noqa: E402
from spolecne import OUT, X0, X1, Z0, Z1, uloz, vystup  # noqa: E402, F401

PESI = ("footway", "path", "pedestrian", "steps", "cycleway", "platform")
MEKKE = ("trava", "les", "pole", "hriste", "voda")
TVRDE = ("vozovka", "parkoviste", "chodnik", "zpevnena")
NEZPEV = ("ground", "grass", "dirt", "earth", "unpaved", "sand", "mud", "wood", "woodchips")
MLAT = ("compacted", "fine_gravel", "gravel", "pebblestone", "grass_paver")


def osm():
    """Osy ulic (jen kudy se dá a smí jet) a osy cest pro pěší."""
    N, W, _ = geo.osm()
    M, F, TM, TF = [], [], [], []
    for i, (n, t) in W.items():
        h = t.get("highway")
        if not h or h in ("proposed", "construction", "corridor", "raceway", "elevator") or t.get("tunnel") in ("yes", "building_passage") or t.get("indoor") == "yes":
            continue
        p = geo.pts(N, W[i])
        if len(p) < 2:
            continue
        p = np.c_[p[:, 0], -p[:, 1]]
        if p[:, 0].max() < X0 or p[:, 0].min() > X1 or p[:, 1].max() < Z0 or p[:, 1].min() > Z1 or t.get("area") == "yes":
            continue
        if t.get("bridge") and t["bridge"] != "no" or int(float(t.get("layer", 0) or 0)) > 0:
            continue
        if h in PESI:
            F.append(LineString(p))
            TF.append(t)
        elif h == "track" or t.get("surface") in NEZPEV + MLAT:
            F.append(LineString(p))
            TF.append(dict(t, _track=1))
        else:
            M.append(LineString(p))
            TM.append(t)
    return np.array(M, object), TM, np.array(F, object), TF


def delky(F, L):
    """Délka os uvnitř každého dílku."""
    t = STRtree(F)
    i, j = t.query(L, predicate="intersects")
    d = shapely.length(shapely.intersection(L[i], F[j]))
    return np.bincount(j, d, minlength=len(F))


def soused(F, vyber, jako):
    """Podíl obvodu dílků z vyber, který sousedí s dílky z masky jako, a jejich vážený jas a barva."""
    t = STRtree(F)
    I = np.flatnonzero(vyber)
    i, j = t.query(F[I], predicate="intersects")
    m = jako[j] & (I[i] != j)
    i, j = i[m], j[m]
    l = shapely.length(shapely.intersection(shapely.boundary(F[I[i]]), shapely.boundary(F[j])))
    return I, i, j, l


def pesi_zony():
    N, W, _ = geo.osm()
    Z = []
    for i, (n, t) in W.items():
        if n[0] == n[-1] and len(n) > 3 and (t.get("highway") == "pedestrian" or t.get("place") == "square" and t.get("surface") == "paving_stones"):
            g = geo.pts(N, W[i])
            Z.append(shapely.Polygon(np.c_[g[:, 0], -g[:, 1]]).buffer(0))
    return np.array([g for g in Z if g.geom_type == "Polygon" and g.area > 60], object)


def rozrizni(P, Z):
    """Dílek, kde je ulice i náměstí pohromadě, rozdělit obrysem náměstí z mapy (vlastnosti ze snímku zdědí obě části)."""
    F = np.array([p[2] for p in P], object)
    t = STRtree(F)
    puv, out = list(range(len(P))), list(P)
    for z in Z:
        for i in t.query(z, predicate="intersects"):
            if P[i][0] not in TVRDE:
                continue
            x = shapely.intersection(F[i], z)
            if not .12 * F[i].area < x.area < .97 * F[i].area or x.area < 60:
                continue
            casti = [g for q in (x, shapely.difference(F[i], z, grid_size=.005)) for g in shapely.get_parts(q) if g.geom_type == "Polygon" and g.area > .4]
            out[i] = (*P[i][:2], casti[0], -1)
            for g in casti[1:]:
                out.append((*P[i][:2], g, -1))
                puv.append(i)
    return out, np.array(puv)


def main():
    Z = pesi_zony()
    P, puv = rozrizni(vystup("plochy_tm.pkl"), Z)
    R = {k: v[puv] for k, v in vystup("snimek_ploch.pkl").items()}
    F = np.array([p[2] for p in P], object)
    R["n"] = np.minimum(R["n"], shapely.area(F))
    D0 = np.array([p[0] for p in P])
    KO = np.array([p[1] for p in P])
    RO = np.array([p[3] for p in P])
    D = D0.astype(object).copy()
    K = KO.copy()
    a = shapely.area(F)
    o = shapely.length(shapely.boundary(F))
    w = 2 * a / np.maximum(o, 1e-6)                      # střední šířka
    dl = o / 2
    M, TM, FO, TF = osm()
    dl_m = np.array([t.get("surface") in ("sett", "paving_stones", "cobblestone", "unhewn_cobblestone") or t["highway"] == "living_street" for t in TM])
    lm, lf = delky(F, M), delky(F, FO)
    ld = delky(F, M[dl_m])                               # dlážděné vjezdy a obytné uličky: plocha značená jako chodník jím zůstane
    A = np.fromfile(OUT + "auta0.bin", dtype=[("x", "<i2"), ("n", "<i2"), ("r", "u1", 6)])
    ta = STRtree(F)
    ca = ta.query(shapely.points(A["x"] / 10., -A["n"] / 10.), predicate="within")
    auta = np.bincount(ca[1], minlength=len(F))
    ndvi, jaro, jas, b, stin, vid = (R[k] for k in ("ndvi", "jaro", "jas", "b", "stin", "n"))
    videt = vid > .15 * a                                # je dílek na snímku dost vidět?
    svetlo = videt & (stin < .72)
    zelen = svetlo & ((jaro > .35) & (ndvi > .06) | (jaro > .55) | (ndvi > .25) & (jaro > .20))
    seda = svetlo & (ndvi < .0) & (jaro < .07) | videt & (stin >= .72) & (ndvi < -.03) & (R["zelen"] < .05)
    tv, me = np.isin(D0, TVRDE), np.isin(D0, ("trava", "les")) | (D0 == "pole") & (a < 1500)
    ulice = np.where(D0 == "chodnik", lm - ld, lm) > np.maximum(5., .30 * np.sqrt(a))
    parkuje = (auta >= 2) & (auta * 14. > .10 * a) & (w > 1.9)
    pesky = lf > np.maximum(2., .5 * dl)

    def dej(m, d, k=None):
        D[m] = d
        if k is not None:
            K[m] = k
    # tvrdé plochy
    pesina = (w < 5.5) & (dl > 7 * w)                    # dlouhý úzký dílek: zarostlá cesta, ne trávník
    m = tv & zelen & (a > 2.5) & ~ulice & (auta < 2) & ~pesina
    dej(m, "trava", 400)
    c = tv & zelen & pesina & ~ulice & (D0 != "parkoviste") & (w > .9)
    dej(c, "chodnik", 799)
    m |= c
    z = tv & ~m
    hl = delky(F, M[[q for q, t in enumerate(TM) if t["highway"] in ("residential", "tertiary", "secondary", "primary", "unclassified", "tertiary_link", "primary_link", "secondary_link")]])
    u = z & ulice & ((D0 != "chodnik") | (w > 4.6) | (w > 3.2) & (hl > .5 * lm)) & ((D0 != "zpevnena") | (w < 13) | (a < 2500))
    dej(u & (w > 1.5), "vozovka", 701)
    p = z & ~u & parkuje
    dej(p, "parkoviste", 704)
    x = z & ~u & ~p & (D0 == "vozovka") & (w < 3.4) & (pesky | (lm < 1) & (dl < 60))
    I, i, j, l = soused(F, x, np.isin(D0, ("dum", "stavba")))
    kdom = np.bincount(i, l, minlength=len(I))
    I2, i2, j2, l2 = soused(F, x, np.isin(D0, ("vozovka", "parkoviste")) & (w > 2.4))
    kvoz = np.bincount(i2, l2, minlength=len(I2))
    q = I[(pesky[I] | (kdom > .8)) & (kvoz < .42 * o[I])]
    D[q], K[q] = "chodnik", 702                          # chodníček ke vchodu má v mapě kód komunikace
    # měkké plochy, které jsou ve skutečnosti zpevněné
    s = me & seda & (a > 6) & (w > .7) & ((KO == 1000) | (ndvi < -.03) | (stin < .4))
    s &= ~(ulice & (a > 2500) & (w > 12))                # celá nová čtvrť na jednom dílku: řeší zastavba.py
    dej(s & ulice, "vozovka", 701)
    dej(s & ~ulice & parkuje, "parkoviste", 704)
    r = s & ~ulice & ~parkuje
    dej(r & pesky & (w < 6), "chodnik", 702)
    dej(r & ~(pesky & (w < 6)) & (b < 7.5), "zpevnena", 1003)
    dej(r & ~(pesky & (w < 6)) & (b >= 7.5), "trava", 797)
    dej(me & ~s & ulice & (w < 9) & (D0 != "pole"), "vozovka", 701)
    # pěšiny mezi dvěma zaměřenými hranami: dlouhé úzké dílky s cestou z mapy nebo holé
    c = me & ~s & (w < 3.6) & (dl > 8 * w) & (pesky | svetlo & (jaro < .16) & (ndvi < .16) & (dl > 14))
    dej(c, "chodnik", 799)
    # pěší zóny: v mapě města vozovka, ve skutečnosti náměstí
    ti = STRtree(F)
    gi, fj = ti.query(Z, predicate="intersects")
    pod = np.bincount(fj, shapely.area(shapely.intersection(Z[gi], F[fj])), minlength=len(F)) / np.maximum(a, 1e-6)
    m = np.isin(D.astype(str), ("vozovka", "zpevnena")) & (pod > .5) & (lm < np.maximum(8, .25 * np.sqrt(a)))
    dej(m, "chodnik", 702)
    # druhé kolo: zálivy a pruhy mezi obrubníky, které osa ulice míjí, patří k vozovce, když vypadají stejně jako ona
    for _ in range(2):
        voz = np.isin(D.astype(str), ("vozovka", "parkoviste"))
        x = (D == "chodnik") & (K == 702) & (w > 1.7) & svetlo & ~pesky & (a < 900)
        I, i, j, l = soused(F, x, voz)
        so = np.bincount(i, l, minlength=len(I))
        n = np.maximum(so, 1e-6)
        dj = np.abs(np.bincount(i, l * jas[j], minlength=len(I)) / n - jas[I])
        db = np.abs(np.bincount(i, l * b[j], minlength=len(I)) / n - b[I])
        q = I[(so > .38 * o[I]) & (dj < 7) & (db < 1.6)]
        D[q], K[q] = "vozovka", 701
        # ostrůvky uvnitř vozovky, které na snímku nejsou
        x = np.isin(D.astype(str), ("chodnik", "trava", "zpevnena")) & (a < 70) & svetlo & (jaro < .1)
        I, i, j, l = soused(F, x, voz)
        so = np.bincount(i, l, minlength=len(I))
        n = np.maximum(so, 1e-6)
        dj = np.abs(np.bincount(i, l * jas[j], minlength=len(I)) / n - jas[I])
        db = np.abs(np.bincount(i, l * b[j], minlength=len(I)) / n - b[I])
        q = I[(so > .86 * o[I]) & (dj < 6) & (db < 1.3) & ~(lf[I] > 1)]
        D[q], K[q] = "vozovka", 701
    zm = collections.Counter()
    pl = collections.Counter()
    for q in np.flatnonzero(D.astype(str) != D0):
        zm[(D0[q], D[q])] += 1
        pl[(D0[q], D[q])] += a[q]
    print("změny druhu:")
    for k, v in sorted(pl.items(), key=lambda q: -q[1])[:24]:
        print("   %-11s → %-11s %5d dílků %8.0f m2" % (*k, zm[k], v))
    # sousední dílky stejné původní plochy a stejného druhu zase spojit
    G = collections.defaultdict(list)
    for q in range(len(F)):
        G[(RO[q], D[q], K[q]) if RO[q] >= 0 else ("x", q, 0)].append(q)
    S = []
    for (r_, *_z), Q in G.items():
        d, k = D[Q[0]], int(K[Q[0]])
        if len(Q) == 1:
            S.append((str(d), k, F[Q[0]]))
            continue
        for g in shapely.get_parts(shapely.union_all(F[Q], grid_size=.001)):
            if g.geom_type == "Polygon" and g.area > .01:
                S.append((str(d), k, g))
    print("dílků", len(F), "ploch", len(S))
    S = zastavba.dopln(S)                                # domy, ulice, chodníky a pěšiny mladší než zaměření
    S = skvrny.dopln(S)                                  # zeleň a pěší prostory schované ve vozovce
    print("celkem", len(S), collections.Counter(q[0] for q in S))
    uloz("plochy0.pkl", S)
    uloz("druhy_zmeny.pkl", [(str(D0[q]), str(D[q]), F[q]) for q in np.flatnonzero(D.astype(str) != D0)])


if __name__ == "__main__":
    main()
