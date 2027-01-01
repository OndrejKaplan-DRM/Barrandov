"""Povrch trati metr po metru ze snímku 5 cm: štěrk s pražci × zatravněná × zpevněná (přejezdy, přechody, zastávky).

Pražce prozradí pravidelný vzor mezi kolejnicemi s roztečí 53 až 74 cm. Kde snímek nic neřekne (stín, tunel), platí tabulka z fotografií v koleje.py;
kde trať křižuje cesta nebo ulice, je povrch zpevněný vždycky. Výstup svrsek.pkl: {kolej: (staničení po 0,5 m, druh)}.
"""
import json
import sys

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d, map_coordinates
from shapely import STRtree
from shapely.geometry import LineString, Point

from spolecne import OUT, uloz, vystup
from znaceni5 import orto5


def pas(P, n, a, b, krok=.05):
    """Jas a zeleň v pásu a..b metrů vpravo od osy, řádek = krok podél osy."""
    e = np.arange(a, b, .05)
    jas, zel = [], []
    for i in range(0, len(P), 160):
        p, m = P[i:i + 160], n[i:i + 160]
        q = p[:, None] + m[:, None] * e[None, :, None]
        o = np.floor(q.reshape(-1, 2).min(0)) - 1
        w = int(np.ceil((q.reshape(-1, 2).max(0) - o).max()) + 2) * 20
        im = orto5(o[0], o[1], w).astype(np.float32)
        u = ((q - o) * 20 - .5).transpose(2, 0, 1)
        k = [map_coordinates(im[..., c], [u[1], u[0]], order=1, mode="nearest") for c in range(3)]
        jas.append(sum(k) / 3)
        zel.append(k[1] - (k[0] + k[2]) / 2)
    return np.concatenate(jas), np.concatenate(zel)


def znaky(o):
    """Pro kolej o: staničení po 0,5 m, síla vzoru pražců 0–1, zeleň, jas a drsnost."""
    s = np.arange(0, o["s"][-1], .05)
    P = np.c_[np.interp(s, o["s"], o["P"][:, 0]), np.interp(s, o["s"], o["P"][:, 1])]
    t = np.gradient(gaussian_filter1d(P, 20, axis=0, mode="nearest"), axis=0)
    t /= np.maximum(np.hypot(*t.T)[:, None], 1e-9)
    n = np.c_[-t[:, 1], t[:, 0]]
    j, z = pas(P, n, -.52, .52)
    r = j.mean(1)
    v = r - gaussian_filter1d(r, 14)
    w = 0.
    for d in np.arange(.53, .74, .0125):                 # rozteč pražců se úsek od úseku liší
        f = v * np.exp(2j * np.pi * s / d)
        w = np.maximum(w, gaussian_filter1d(f.real, 26) ** 2 + gaussian_filter1d(f.imag, 26) ** 2)
    e = gaussian_filter1d(v * v, 26)
    praz = 2 * w / np.maximum(e, 1e-3)
    ab = pas(P, n, .95, 1.35)
    zel = gaussian_filter1d((z.mean(1) + ab[1].mean(1)) / 2, 12)
    dr = gaussian_filter1d(j.std(1), 12)
    u = np.arange(0, len(s), 10)
    return s[u], praz[u], zel[u], gaussian_filter1d(r, 12)[u], dr[u], np.sqrt(e)[u]


def krizeni(o, vule=.4):
    """Úseky staničení, kde kolej křižuje ulice (šířka vozovky) nebo cesta (3,2 m)."""
    J = json.load(open(OUT + "site0.json", encoding="utf-8"))
    l = LineString(o["P"])
    S = vystup("plochy.pkl")
    V = np.array([p for d, _, p in S if d in ("vozovka", "parkoviste")], object)
    tv = STRtree(V)
    U = []
    for e in J["pe"]:
        if len(e[3]) < 2 or e[2] == 1:
            continue
        q = LineString([(x, -n) for x, n in e[3]])
        for b in shapely.get_parts(shapely.intersection(q, l)):
            if b.geom_type == "Point":
                U.append((l.project(b), max(1.6, e[4]) + vule, "cesta"))
    for e in J["edges"]:
        if e[10]:
            continue
        q = LineString([(x, -n) for x, n, *_ in e[7]])
        for b in shapely.get_parts(shapely.intersection(q, l)):
            if b.geom_type != "Point":
                continue
            w = 3.6
            for k in (4., 6.):                           # šířka ulice těsně vedle trati
                for zn in (1, -1):
                    m = q.interpolate(np.clip(q.project(b) + zn * k, 0, q.length))
                    a, c = np.asarray(q.interpolate(max(0, q.project(m) - .5)).coords[0]), np.asarray(q.interpolate(min(q.length, q.project(m) + .5)).coords[0])
                    d = (c - a) / max(np.hypot(*(c - a)), 1e-9)
                    m = np.asarray(m.coords[0])
                    r = LineString([m - np.array([-d[1], d[0]]) * 9, m + np.array([-d[1], d[0]]) * 9])
                    for g in shapely.get_parts(shapely.intersection(shapely.union_all(V[tv.query(r, predicate="intersects")]), r)):
                        if g.distance(Point(m)) < .3:
                            w = max(w, min(g.length / 2, 8.))
            U.append((l.project(b), w + vule, "ulice"))
    return U


def plocha():
    """Kde technická mapa trať ještě nezná (nové úseky), dostane pás 1,75 m kolem osy druh „trat“ místo trávy nebo pole."""
    S, O = vystup("plochy.pkl"), vystup("osy.pkl")
    pasy = []
    for o in O.values():
        t = np.array([str(q) for q in o["t"]]) == "."
        z = np.r_[0, np.flatnonzero(t[1:] != t[:-1]) + 1, len(t)]
        pasy += [LineString(o["P"][a:b]).buffer(1.75, cap_style="flat") for a, b in zip(z[:-1], z[1:]) if t[a] and b - a > 2]
    B = shapely.union_all(pasy, grid_size=.01).buffer(.7).buffer(-.7)        # i mezikolejní pruh
    shapely.prepare(B)
    out, nove = [], []
    for s in S:
        if s[0] in ("trava", "pole", "les", "hlina", "louka") and B.intersects(s[2]):
            u = shapely.intersection(s[2], B, grid_size=.01)
            if u.area > .3:
                nove += [g for g in shapely.get_parts(u) if g.geom_type == "Polygon" and g.area > .05]
                out += [(s[0], s[1], g) for g in shapely.get_parts(shapely.difference(s[2], B, grid_size=.01)) if g.geom_type == "Polygon" and g.area > .02]
                continue
        out.append(s)
    out += [("trat", 705, g) for g in shapely.get_parts(shapely.union_all(nove, grid_size=.01)) if g.geom_type == "Polygon"]
    uloz("plochy.pkl", out)
    print("trať tam, kde byla tráva: %.0f m²" % sum(g.area for g in nove), "ploch", len(S), "→", len(out))


def zlutost(P, krok=8):
    """Žlutost (b* v Lab) povrchu mezi kolejnicemi, medián z 0,8 m: asfalt 0–3, betonové panely a dlažba 4–10."""
    import cv2
    import znaceni5 as Z5
    i = np.arange(0, len(P), krok)
    v = np.full(len(i), np.nan)
    for n, (x, z) in enumerate(P[i]):
        a = Z5.orto5(x - .4, z - .4, 16)
        if a.any():
            v[n] = np.median(cv2.cvtColor(a, cv2.COLOR_BGR2LAB)[..., 2]) - 128.
    ok = ~np.isnan(v)
    v = np.interp(np.arange(len(v)), np.flatnonzero(ok), v[ok]) if ok.any() else np.full(len(v), 5.)
    return np.interp(np.arange(len(P)), i, np.median(np.stack([np.roll(v, 1), v, np.roll(v, -1)]), 0))


# úseky, kde snímek ruší stíny přístřešků a svah zářezu; ověřeno na fotografiích a narovnaném snímku (staničení koleje A)
PRESNE = [(2296, 2331.5, "travnata_trat"), (2331.5, 2337.4, "koleje_panel"), (2337.4, 2414.6, "koleje_kostky"), (2414.6, 2524, "travnata_trat"),
          (958.5, 964, "sterk"), (971, 1006, "sterk"), (1006, 1092, "koleje_kostky"), (1447, 1514, "koleje_cihla"), (1514, 1584, "koleje_kostky"), (1584, 1590, "koleje_cihla"), (1590, 1595, "sterk"),
          (1902, 1940, "koleje_cihla"), (1940, 2016, "sterk"), (3191, 3220.5, "koleje_panel"), (3220.5, 3290, "sterk"), (3290, 3298, "koleje_cihla"), (3298, 3306, "sterk"),
          (3670, 3737, "koleje_cihla"), (4715, 4783, "sterk"), (4783, 4803, "trat_asfalt"), (4803, 4930, "koleje_kostky")]      # od Hlubočep podle snímků z kabiny (Panoramax 3. 3. 2026)


def main():
    from koleje import typ_tabulka
    O = vystup("osy.pkl")
    A = O["A"]
    from scipy.spatial import cKDTree
    ka = cKDTree(A["P"])
    out = {}
    for k, o in O.items():
        s, praz, zel, jas, dr, ro = znaky(o)
        p = np.c_[np.interp(s, o["s"], o["P"][:, 0]), np.interp(s, o["s"], o["P"][:, 1])]
        sa = A["s"][ka.query(p)[1]]
        tab = np.array([typ_tabulka(v) if k in "AB" else "sterk" for v in sa], object)
        tun = np.array([str(q) for q in o["t"]])[np.clip(np.searchsorted(o["s"], s), 0, len(o["s"]) - 1)]
        vidi = (jas > 55) & (tun == ".")
        r = dr / np.maximum(jas, 1)                      # štěrk s pražci je mezi kolejnicemi zrnitý, dlažba a panely hladké
        sterk = vidi & ((r > .055) | (praz > .45) & (ro > 5))
        zelena = vidi & ~sterk & (zel > 5.5)
        zpev = vidi & ~sterk & ~zelena & (r < .047)
        d = tab.copy()
        d[sterk] = "sterk"
        d[zelena] = "travnata_trat"
        nove = zpev & np.isin(tab, ["sterk", "travnata_trat"])
        d[nove] = "koleje_panel"
        if nove.any():
            d[nove & (zlutost(p) < 3.4)] = "trat_asfalt"
        # stín stožáru nebo závěsu vypadá jako štěrk: krátký úsek mezi dvěma stejnými se zaplní, zbytky do 2 m vezme soused
        for mez in (2., 3.5, 2.):
            z = np.r_[0, np.flatnonzero(d[1:] != d[:-1]) + 1, len(d)]
            for a, b in zip(z[:-1], z[1:]):
                l = (b - a) * .5
                if a > 0 and (l < min(mez, 2.) or l < mez and b < len(d) and d[a - 1] == d[b] and d[a] == "sterk"):
                    d[a:b] = d[a - 1]
        for u, w, _ in krizeni(o):
            m = (np.abs(s - u) < w) & np.isin(d, ["sterk", "travnata_trat"]) & (tun == ".")
            d[m] = "koleje_panel"
        if k[0] == "L":                                  # smyčky jsou vydlážděné celé; pražce jen na konci, kde kolej vjíždí do zastávky
            i = int(np.flatnonzero(d != "sterk").max(initial=-1)) + 1
            hl = d[(d == "koleje_panel") | (d == "trat_asfalt")]
            d[:i][np.isin(d[:i], ["sterk", "travnata_trat"])] = "trat_asfalt" if (hl == "trat_asfalt").sum() > len(hl) / 2 else "koleje_panel"
            if (len(d) - i) * .5 > 75:
                d[i:] = d[i - 1]
        if k in "AB":
            for a, b, t in PRESNE:
                d[(sa >= a) & (sa < b)] = t
        out[k] = (s, d)
        z = np.r_[0, np.flatnonzero(d[1:] != d[:-1]) + 1, len(d)]
        print(k, "úseků", len(z) - 1, {t: round(float((d == t).sum() * .5)) for t in np.unique(d.astype(str))}, "změna proti tabulce %.0f m" % (.5 * (d != tab).sum()))
        if "-v" in sys.argv:
            print("  ", [(int(s[a]), d[a][:12], round((b - a) * .5, 1)) for a, b in zip(z[:-1], z[1:])])
    uloz("svrsek.pkl", out)


if __name__ == "__main__":
    plocha() if "plocha" in sys.argv else main()
