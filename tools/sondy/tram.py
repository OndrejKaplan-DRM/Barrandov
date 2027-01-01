"""Sonda 2 · tramvaj: koleje, troleje, zastávky tam a zpět, průjezdný průřez, křížení s ulicí a chodníkem.

python3 tram.py [jen kontrola, …]. Pravidla a jejich původ jsou v docs/SONDY.md."""
import json
import os
import pickle
import sys

import numpy as np
import shapely
from shapely import STRtree
from shapely.geometry import LineString

from zaklad import DATA, HRANICE, O, OUT, Svet, Zprava, vystup

from smycky import KOLEJE  # noqa: E402  (tools/gen2 přidává do cesty zaklad)

S = Svet()
Z = Zprava("tram")
PRUREZ = 1.60                                            # půl šířky vozu 1,25 m + 0,35 m vůle


def osa(k, krok=1.):
    """Osa koleje po stejných krocích: x, z, výška, staničení a příznak tunelu."""
    p = S.json("tram")["paths"][k]
    x, z, y = np.array(p["x"], float), -np.array(p["n"], float), np.array(p["y"], float)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
    u = np.arange(0, s[-1], krok)
    i = np.clip(np.searchsorted(s, u), 0, len(s) - 1)
    return dict(P=np.c_[np.interp(u, s, x), np.interp(u, s, z)], y=np.interp(u, s, y), s=u, tun=np.array([c == "T" for c in p["t"]])[i], most=np.array([c == "M" for c in p["t"]])[i],
                stops=p["stops"], names=p["names"])


def normaly(P):
    t = np.gradient(P, axis=0)
    t /= np.maximum(np.hypot(*t.T)[:, None], 1e-9)
    return t, np.stack([-t[:, 1], t[:, 0]], 1)


def shluk(i, mez=12):
    """Souvislé úseky indexů."""
    i = np.asarray(i)
    return np.split(i, np.flatnonzero(np.diff(i) > mez) + 1) if len(i) else []


def geometrie():
    rmin = 1e9
    for k in KOLEJE:
        o = osa(k, 2.)
        P = o["P"]
        d = np.diff(P, axis=0)
        a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
        kr = np.diff(a) / 2.                             # křivost 1/m
        kh = np.convolve(np.pad(kr, 3, mode="edge"), np.ones(7) / 7, "valid")
        if len(kh):
            rmin = min(rmin, 1 / max(np.abs(kh).max(), 1e-6))
        for q in shluk(np.flatnonzero(np.abs(kr - kh) > .02)):   # zlom proti plynulé křivosti (R 50 m = 0,02)
            i = q[np.argmax(np.abs(kr - kh)[q])] + 1
            Z.nalez("zlom koleje", *P[i], abs(np.degrees((kr - kh)[i - 1] * 2)), "kolej %s, staničení %.0f m, zlom %.1f°" % (k, i * 2, np.degrees(abs((kr - kh)[i - 1] * 2))), d[i])
        g = np.gradient(o["y"], 2.)
        for q in shluk(np.flatnonzero(np.abs(g) > .085)):
            Z.nalez("sklon koleje přes 8,5 %", *P[q[len(q) // 2]], np.abs(g[q]).max() * 100, "kolej %s, %.1f %%" % (k, np.abs(g[q]).max() * 100))
        w = 5
        dg = np.abs(g[w:] - g[:-w])                      # změna sklonu na 10 m
        for q in shluk(np.flatnonzero(dg > .025)):
            i = q[np.argmax(dg[q])]
            Z.nalez("výškový zlom koleje", *P[i + 2], dg[i] * 100, "kolej %s, staničení %.0f m, %.1f %% na 10 m" % (k, i * 2, dg[i] * 100), d[min(i, len(d) - 1)])
    Z.mira("nejmenší poloměr oblouku", rmin, " m", "20 a víc")
    A, B = osa("A"), osa("B")
    lb = LineString(B["P"])
    r = shapely.distance(shapely.points(A["P"]), lb)
    m = (A["s"] > 40) & (A["s"] < A["s"][-1] - 40) & (r < 9)
    Z.mira("osová vzdálenost kolejí, medián", np.median(r[m]), " m", "3,0–3,6")
    for q in shluk(np.flatnonzero(m & (r < 2.75))):
        Z.nalez("koleje moc blízko sebe", *A["P"][q[len(q) // 2]], r[q].min(), "%.2f m v délce %d m" % (r[q].min(), len(q)))
    sk = np.abs(np.r_[np.zeros(6), r[12:] - r[:-12], np.zeros(6)])
    for q in shluk(np.flatnonzero(m & (sk > .55))):
        Z.nalez("skok v osové vzdálenosti", *A["P"][q[len(q) // 2]], sk[q].max(), "%.2f m na 12 m" % sk[q].max())


def zastavky():
    """Nástupiště tam a zpět proti sobě a proti skutečnosti (zaměřené označníky, OSM)."""
    A, B = osa("A"), osa("B")
    la = LineString(A["P"])
    b = pickle.load(open(DATA + "dtm/body.pkl", "rb"))
    D = np.array([(f["geometry"]["x"] - O[0], O[1] - f["geometry"]["y"]) for f in b if f["attributes"]["CTMTP_KOD"] == 75240 and f.get("geometry")])
    J = json.load(open(DATA + "osm.json", encoding="utf-8"))
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 32633, always_xy=True)
    M = []
    for lon, lat, t in J["nodes"].values():
        if t and t.get("railway") == "tram_stop":
            e, n = tr.transform(lon, lat)
            M.append((e - O[0], O[1] - n, t.get("name", "")))
    for n, sa in zip(A["names"], A["stops"]):
        if n not in B["names"]:
            continue
        sb = B["stops"][B["names"].index(n)]
        pa, pb = (np.array([np.interp(s, o["s"], o["P"][:, i]) for i in (0, 1)]) for s, o in ((sa, A), (sb, B)))
        roz = abs(la.project(shapely.Point(pb)) - sa)
        m = [np.hypot(q[0] - p[0], q[1] - p[1]) for p in (pa, pb) for q in M if q[2] == n]
        d = min(np.hypot(*(D - p).T).min() for p in (pa, pb))
        Z.mira("zastávka %s: čela tam a zpět" % n, roz, " m", "nejbližší značka v mapě %.0f m, zaměřený označník %.0f m" % (min(m) if m else 999, d))
        if m and min(m) > 25:
            Z.nalez("zastávka daleko od značky v mapě", *pa, min(m), n)


def prurez():
    """Do průjezdného průřezu nesmí strom, sloup, lampa, plot ani dům."""
    o = S.objekty
    V = [("strom", np.c_[S.stromy["x"], S.stromy["z"]])] + [(k, np.array([(q[0], -q[1]) for q in o[k]])) for k in ("lampy", "stozary", "lavicky", "kose", "skrine", "busstop")]
    dum = S.druh("dum")
    td = STRtree(dum)
    for k in KOLEJE:
        c = osa(k)
        l = LineString(c["P"])
        for jm, P in V:
            if not len(P):
                continue
            d = shapely.distance(shapely.points(P), l)
            for i in np.flatnonzero(d < PRUREZ):
                if c["tun"][int(np.argmin(np.hypot(*(c["P"] - P[i]).T)))]:
                    continue                             # nad tunelem roste a stojí cokoli
                Z.nalez("%s v průjezdném průřezu" % jm, *P[i], d[i], "%.2f m od osy koleje %s" % (d[i], k))
        volno = ~(c["tun"] | c["most"])
        for i in td.query(l, predicate="dwithin", distance=PRUREZ - .1):
            j = np.flatnonzero(shapely.distance(shapely.points(c["P"]), dum[i]) < PRUREZ - .1)
            if len(j) and volno[j].any():
                Z.nalez("dům v průjezdném průřezu", *c["P"][j[len(j) // 2]], len(j), "%d m koleje %s" % (len(j), k))


def povrch():
    """Kolej leží na tělese; přes ulici a chodník je mezi kolejnicemi pevný povrch."""
    from mat import M as MAT_
    jm = {v: k for k, v in MAT_.items()}
    P = vystup("povrchy.pkl")
    P = [q for q in P if q[0] in jm]                     # díra v terénu (náměstí) povrchem není
    G = np.array([p for _, p in P], object)
    K = np.array([jm[k] for k, _ in P])
    t = STRtree(G)
    mimo = cel = 0
    TEL = ("sterk", "travnata_trat", "koleje_panel", "koleje_kostky", "koleje_cihla", "trat_asfalt", "zlab", "asfalt", "kostky", "beton")
    for k in KOLEJE:
        c = osa(k)
        i, j = t.query(shapely.points(c["P"]), predicate="within")
        m = np.array(["nic"] * len(c["P"]), object)
        m[i] = K[j]
        zem = ~(c["tun"] | c["most"]) & (c["P"][:, 0] < HRANICE)
        x = zem & ~np.isin(m.astype(str), TEL)
        cel += zem.sum()
        mimo += x.sum()
        for q in shluk(np.flatnonzero(x)):
            if len(q) > 3:
                Z.nalez("kolej mimo tramvajové těleso", *c["P"][q[len(q) // 2]], len(q), "%d m koleje %s, povrch %s" % (len(q), k, m[q[len(q) // 2]]))
    Z.mira("kolej mimo těleso", 100 * mimo / max(cel, 1), " %", "0")
    J = json.load(open(DATA + "osm.json", encoding="utf-8"))
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, 32633, always_xy=True)
    l = shapely.union_all([LineString(osa(k)["P"]) for k in KOLEJE])
    n = 0
    for lon, lat, tg in J["nodes"].values():
        if tg and tg.get("railway") in ("tram_crossing", "tram_level_crossing"):
            e, s = tr.transform(lon, lat)
            p = shapely.Point(e - O[0], O[1] - s)
            if p.x > HRANICE or l.distance(p) > 2:
                continue
            n += 1
            i = t.query(p, predicate="within")
            if len(i) and K[i[0]] in ("sterk", "travnata_trat", "trava", "louka"):
                Z.nalez("křížení bez pevného povrchu", p.x, p.y, 1, "%s, povrch %s" % ("ulice" if "level" in tg["railway"] else "chodník", K[i[0]]))
    Z.mira("křížení trati s ulicí a chodníkem", n)


def trolej():
    f = OUT + "troleje.pkl"
    if not os.path.exists(f):
        return
    T = pickle.load(open(f, "rb"))
    for k, d in T["draty"].items():
        c = osa(k)
        l = LineString(c["P"])
        q = shapely.distance(shapely.points(d["W"][:, [0, 2]]), l)
        for i in shluk(np.flatnonzero(q > .45), 4):
            j = i[np.argmax(q[i])]
            Z.nalez("trolej mimo osu koleje", *d["W"][j, [0, 2]], q[j], "%.2f m, kolej %s" % (q[j], k))
        r = np.diff(d["podpory"])
        for i in np.flatnonzero(r > 62):
            s = (d["podpory"][i] + d["podpory"][i + 1]) / 2
            Z.nalez("trolej bez podpory", np.interp(s, c["s"], c["P"][:, 0]), np.interp(s, c["s"], c["P"][:, 1]), r[i], "%.0f m, kolej %s" % (r[i], k))
        Z.mira("trolej %s: podpor, největší rozpětí" % k, r.max() if len(r) else 0, " m", "%d podpor; obvykle do 60 m" % len(d["podpory"]))
    P = np.array(T["stozary"])
    for k in KOLEJE:
        l = LineString(osa(k)["P"])
        d = shapely.distance(shapely.points(P), l)
        for i in np.flatnonzero(d < 1.45):
            Z.nalez("stožár v průjezdném průřezu", *P[i], d[i], "%.2f m od osy koleje %s" % (d[i], k))


def teren():
    """Otevřená trať leží na dnešním terénu: násep nebo zářez přes metr, který v měření není, znamená zastaralou niveletu."""
    from spolecne import DATA
    H = np.load(DATA + "vysky_dmp_05m.npy", mmap_mode="r")
    n = 0
    for k in KOLEJE:
        o = osa(k, 2.)
        P = o["P"]
        h = np.array([np.median(H[int((z + 1792) * 2) - 1:int((z + 1792) * 2) + 2, int((x + 2304) * 2) - 1:int((x + 2304) * 2) + 2]) - 300 for x, z in P])
        d = o["y"] - h                                   # model povrchu: kolej na zemi ≈ 0, pod mostem nebo trolejí bývá povrch výš
        kr = np.convolve((o["tun"] | o["most"]).astype(float), np.ones(31), "same") > 0
        q_ = np.flatnonzero((np.abs(d) > 1.) & (d > -6) & ~kr)
        n += len(q_) * 2
        for q in shluk(q_, 4):
            if len(q) >= 6:
                i = q[len(q) // 2]
                Z.nalez("kolej mimo dnešní terén", *P[i], abs(np.median(d[q])), "kolej %s, %.0f–%.0f m, %+.1f m proti měření" % (k, q[0] * 2, q[-1] * 2, np.median(d[q])))
    Z.mira("kolej víc než 1 m od měřeného povrchu", n, "m")


def zeleznice():
    """Trať vlaků: na terénu nebo na mostě, po kterém v mapě vede kolej, plynulý sklon, volný průřez, zastavení u nástupiště."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uzly"))
    from zdroje import Zdroje
    q = Zdroje().osm
    mosty = shapely.union_all([g for g, t in zip(q["cesty"], q["c_vl"]) if t.get("railway") == "rail" and t.get("bridge") not in (None, "no")])
    stromy, dum = np.c_[S.stromy["x"], S.stromy["z"]], S.druh("dum")
    td = STRtree(dum)
    mimo = strmo = 0
    for k, (P, y) in enumerate(vystup("vlakove_osy.pkl")):
        d = y - .34 - S.vyska(*P.T)
        i = np.flatnonzero((np.abs(d) > 1.2) & (shapely.distance(shapely.points(P), mosty) > 14))
        mimo += len(i)
        for u in shluk(i, 4):
            if len(u) >= 5:
                Z.nalez("železnice mimo terén", *P[u[len(u) // 2]], abs(np.median(d[u])), "osa %d, %d m, %+.1f m" % (k, len(u), np.median(d[u])))
        g = np.abs(y[10:] - y[:-10]) / 10 if len(y) > 10 else np.zeros(1)
        strmo += int((g > .036).sum())
        for u in shluk(np.flatnonzero(g > .036), 8):
            Z.nalez("železnice má skok ve sklonu", *P[u[len(u) // 2]], g[u].max(), "osa %d, %.1f %%" % (k, 100 * g[u].max()))
        l = LineString(P)
        for i in np.flatnonzero(shapely.distance(shapely.points(stromy), l) < 1.9):
            Z.nalez("strom v průřezu železnice", *stromy[i], 1, "osa %d" % k)
        for i in td.query(l, predicate="dwithin", distance=1.7):
            Z.nalez("dům v průřezu železnice", *shapely.get_coordinates(dum[i].centroid)[0], 1, "osa %d" % k)
    V = S.json("vlaky")
    st = [(n["t"], n["p"][0], n["p"][2]) for n in S.json("stavby")["cedule"] if n["d"] == "vlak"]
    zast = {(c, o[j]) for v in V["spoje"]["prac"] for c, o in [(v[1], v[4])] for j in range(2, len(o), 3)}
    for c, s in sorted(zast):
        C = V["cesty"][c]
        x, z = np.array(C["x"]), -np.array(C["n"])
        u = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
        if 0 < s < u[-1]:
            a = np.array([np.interp(s, u, x), np.interp(s, u, z)])
            r = min((np.hypot(a[0] - p, a[1] - w), t) for t, p, w in st)
            if r[0] > 45:
                Z.nalez("vlak staví mimo nástupiště", *a, r[0], "nejbližší je %s, %.0f m" % (r[1], r[0]))
    Z.mira("železnice víc než 1,2 m od terénu mimo mosty", mimo, "m")
    Z.mira("železnice ve sklonu přes 3,6 %", strmo, "m")


def main():
    vse = dict(geometrie=geometrie, zastavky=zastavky, prurez=prurez, povrch=povrch, trolej=trolej, teren=teren, zeleznice=zeleznice)
    for k in sys.argv[1:] or vse:
        vse[k]()
    Z.uloz(6)


if __name__ == "__main__":
    main()
